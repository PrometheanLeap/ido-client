"""Interrupt-and-resume helper.

This module provides :class:`InterruptResume` — a high-level helper that
combines surface creation with either polling or callback-based waiting to
give you a single ``await interrupt(...)`` call that returns the human's
response.

Two modes:

1. **Polling** (default, no callback server needed)::

       ir = InterruptResume(client)
       result = await ir.interrupt(
           title="Approve deployment?",
           context="PR #142",
           surface_type=SurfaceType.APPROVAL,
       )
       if result.approved:
           ...

2. **Callback** (requires a running :class:`CallbackServer`)::

       ir = InterruptResume(client, callback_server=server)
       result = await ir.interrupt(...)
       # The agent is "paused" here until the human responds
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any

from ido_client.callback import CallbackServer, QueuedHandler
from ido_client.client import IdoClient
from ido_client.exceptions import IdoTimeoutError
from ido_client.models import (
    CallbackPayload,
    CreateSurfaceRequest,
    SurfaceType,
    Task,
    TaskResult,
)


@dataclass
class ResumeOutcome:
    """The result of an interrupt-resume cycle."""

    task_id: str
    surface_id: str
    status: str
    user_input: dict[str, Any] = field(default_factory=dict)
    task: Task | None = None
    payload: CallbackPayload | None = None

    @property
    def approved(self) -> bool:
        """True if the human approved / completed the surface."""
        return self.status.upper() in ("COMPLETED", "TASK_STATE_COMPLETED")

    @property
    def rejected(self) -> bool:
        """True if the human rejected the surface."""
        return self.status.upper() in ("REJECTED", "TASK_STATE_REJECTED")

    @property
    def cancelled(self) -> bool:
        """True if the surface was cancelled."""
        return self.status.upper() in ("CANCELLED", "TASK_STATE_CANCELLED")

    @property
    def expired(self) -> bool:
        """True if the surface expired before a human responded."""
        return self.status.upper() in ("EXPIRED", "TASK_STATE_FAILED")


class InterruptResume:
    """High-level interrupt-and-resume helper.

    Wraps an :class:`IdoClient` and optionally a :class:`CallbackServer` to
    provide a single ``await interrupt(...)`` call that blocks until the human
    responds.

    Parameters
    ----------
    client:
        The :class:`IdoClient` to send surfaces through.
    callback_server:
        Optional running callback server. If provided, interrupts will use
        the callback mechanism (the agent is truly paused — no polling).
        If ``None``, interrupts will poll the task status.
    poll_interval:
        Seconds between polls (polling mode only).
    """

    def __init__(
        self,
        client: IdoClient,
        *,
        callback_server: CallbackServer | None = None,
        poll_interval: float = 2.0,
    ) -> None:
        self.client = client
        self.callback_server = callback_server
        self.poll_interval = poll_interval

    async def interrupt(
        self,
        request: CreateSurfaceRequest,
        *,
        timeout: float = 300.0,
    ) -> ResumeOutcome:
        """Send a surface and block until the human responds.

        Parameters
        ----------
        request:
            The surface specification.
        timeout:
            Maximum seconds to wait for a response.

        Returns
        -------
        ResumeOutcome
            The human's response.
        """
        # If we have a callback server, inject its URL into the request
        if self.callback_server and not request.configuration:
            from ido_client.models import Configuration, PushNotificationConfig

            request.configuration = Configuration(
                push_notification_config=PushNotificationConfig(
                    url=self.callback_server.callback_url,
                )
            )

        result = await self.client.send(request)

        if self.callback_server:
            return await self._wait_callback(result, timeout=timeout)
        return await self._wait_poll(result, timeout=timeout)

    async def interrupt_approval(
        self,
        title: str,
        context: str,
        *,
        user_id: str | None = None,
        timeout: float = 300.0,
    ) -> ResumeOutcome:
        """Convenience — send an approval and wait for the decision."""
        return await self.interrupt(
            CreateSurfaceRequest(
                surface_type=SurfaceType.APPROVAL,
                surface_title=title,
                context=context,
                user_id=user_id,
            ),
            timeout=timeout,
        )

    async def _wait_poll(self, result: TaskResult, *, timeout: float) -> ResumeOutcome:
        """Poll the task until it reaches a terminal state."""
        task = await self.client.wait_for_result(
            result.task_id,
            poll_interval=self.poll_interval,
            timeout=timeout,
        )
        user_input = {}
        if task.artifacts and isinstance(task.artifacts, dict):
            user_input = task.artifacts.get("user_input", task.artifacts)
        return ResumeOutcome(
            task_id=result.task_id,
            surface_id=result.surface_id,
            status=task.status or "UNKNOWN",
            user_input=user_input,
            task=task,
        )

    async def _wait_callback(self, result: TaskResult, *, timeout: float) -> ResumeOutcome:
        """Wait for a callback payload for this task."""
        if not self.callback_server or not isinstance(
            self.callback_server.handler, QueuedHandler
        ):
            # Fall back to polling if the server doesn't use a QueuedHandler
            return await self._wait_poll(result, timeout=timeout)

        try:
            payload = await asyncio.wait_for(
                self.callback_server.handler.wait_for(result.task_id, timeout=timeout),
                timeout=timeout,
            )
        except asyncio.TimeoutError as exc:
            raise IdoTimeoutError(
                f"Callback for task {result.task_id} not received within {timeout}s"
            ) from exc

        return ResumeOutcome(
            task_id=result.task_id,
            surface_id=result.surface_id,
            status=payload.status,
            user_input=payload.user_input,
            payload=payload,
        )
