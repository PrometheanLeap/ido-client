"""High-level Ido client — the main entry point.

Ido is a human-in-the-loop gateway. An AI agent uses it to interrupt its
workflow, ask a human for input or a decision, and resume once the human
responds. Typical flow::

    # Agent does research, then asks a human to approve a trade
    client = IdoClient(IdoConfig.from_env())

    # Park: agent sends surface and exits immediately
    result = await client.send(
        CreateSurfaceRequest(
            surface_type=SurfaceType.FORM,
            surface_title="Trade Confirmation Required",
            context=(
                "NVDA is up 4.2 % today. Based on your portfolio target "
                "allocation, I recommend buying 10 shares at ~$875."
            ),
            user_id="trader@example.com",
            inputs_schema={
                "properties": {
                    "decision": {
                        "type": "string",
                        "enum": ["execute", "skip", "modify"],
                        "description": "What should I do with this trade?",
                    },
                    "quantity": {
                        "type": "number",
                        "description": "Override share quantity (leave blank to use 10)",
                    },
                    "notes": {"type": "string", "description": "Any instructions"},
                },
                "required": ["decision"],
            },
        )
    )
    # task_id identifies this parked interaction
    task_id = result.task_id

    # Resume (later, when human submits):
    task = await client.wait_for_result(task_id)
    if task.artifacts["decision"] == "execute":
        qty = task.artifacts.get("quantity", 10)
        print(f"Executing: buy {qty} NVDA shares")
"""

from __future__ import annotations

import asyncio
from typing import Any

from ido_client.config import IdoConfig
from ido_client.exceptions import IdoTimeoutError
from ido_client.models import (
    AgentCard,
    CreateSurfaceRequest,
    Surface,
    SurfaceType,
    Task,
    TaskResult,
)
from ido_client.protocols import Protocol, create_protocol


class IdoClient:
    """High-level async client for the Ido human-in-the-loop gateway.

    Parameters
    ----------
    config:
        :class:`~ido_client.config.IdoConfig` with base URL, API key, and
        protocol selection.
    """

    def __init__(self, config: IdoConfig | None = None) -> None:
        self.config = config or IdoConfig.from_env()
        self._protocol: Protocol = create_protocol(self.config)

    # ── Properties ───────────────────────────────────────────

    @property
    def protocol(self) -> Protocol:
        """The underlying protocol implementation (REST / A2A / MCP)."""
        return self._protocol

    # ── Send / interrupt ──────────────────────────────────────

    async def send(self, request: CreateSurfaceRequest) -> TaskResult:
        """Create a surface (an "interrupt" to a human).

        Parameters
        ----------
        request:
            The surface specification — type, title, context, schema, layout.

        Returns
        -------
        TaskResult
            Contains ``task_id`` and ``surface_id`` for tracking.
        """
        return await self._protocol.send_surface(request)

    async def send_approval(
        self,
        title: str,
        context: str,
        *,
        user_id: str | None = None,
        callback_url: str | None = None,
        callback_token: str | None = None,
        idempotency_key: str | None = None,
    ) -> TaskResult:
        """Convenience helper — send an approval surface."""
        from ido_client.models import Configuration, PushNotificationConfig

        configuration = None
        if callback_url:
            configuration = Configuration(
                push_notification_config=PushNotificationConfig(
                    url=callback_url, token=callback_token
                )
            )
        return await self.send(
            CreateSurfaceRequest(
                surface_type=SurfaceType.APPROVAL,
                surface_title=title,
                context=context,
                user_id=user_id,
                idempotency_key=idempotency_key,
                configuration=configuration,
            )
        )

    async def send_form(
        self,
        title: str,
        context: str,
        inputs_schema: dict[str, Any],
        *,
        a2ui_layout: list[dict[str, Any]] | None = None,
        user_id: str | None = None,
        callback_url: str | None = None,
        callback_token: str | None = None,
        idempotency_key: str | None = None,
    ) -> TaskResult:
        """Convenience helper — send a form surface."""
        from ido_client.models import Configuration, PushNotificationConfig

        configuration = None
        if callback_url:
            configuration = Configuration(
                push_notification_config=PushNotificationConfig(
                    url=callback_url, token=callback_token
                )
            )
        return await self.send(
            CreateSurfaceRequest(
                surface_type=SurfaceType.FORM,
                surface_title=title,
                context=context,
                inputs_schema=inputs_schema,
                a2ui_layout=a2ui_layout,
                user_id=user_id,
                idempotency_key=idempotency_key,
                configuration=configuration,
            )
        )

    async def send_notification(
        self,
        title: str,
        context: str,
        *,
        severity: str = "info",
        user_id: str | None = None,
    ) -> TaskResult:
        """Convenience helper — send a notification surface."""
        from ido_client.models import Severity

        return await self.send(
            CreateSurfaceRequest(
                surface_type=SurfaceType.NOTIFICATION,
                surface_title=title,
                context=context,
                severity=Severity(severity),
                user_id=user_id,
            )
        )

    # ── Poll / resume ────────────────────────────────────────

    async def get_task(self, task_id: str) -> Task:
        """Poll a task's current status."""
        return await self._protocol.get_task(task_id)

    async def list_tasks(self) -> list[Task]:
        """List all tasks for this API key."""
        return await self._protocol.list_tasks()

    async def get_surface(self, surface_id: str) -> Surface:
        """Fetch full surface details (components, schema, data)."""
        return await self._protocol.get_surface(surface_id)

    async def cancel_task(self, task_id: str) -> dict[str, Any]:
        """Cancel a task / decline a surface."""
        return await self._protocol.cancel_task(task_id)

    async def submit_surface(
        self,
        surface_id: str,
        user_input: dict[str, Any] | None = None,
        decision: str | None = None,
    ) -> dict[str, Any]:
        """Submit a response to a surface (agent-as-human pattern)."""
        return await self._protocol.submit_surface(surface_id, user_input, decision)

    async def wait_for_result(
        self,
        task_id: str,
        *,
        poll_interval: float = 2.0,
        timeout: float = 300.0,
    ) -> Task:
        """Poll a task until it reaches a terminal state or times out.

        Terminal states: ``TASK_STATE_COMPLETED``, ``TASK_STATE_REJECTED``,
        ``TASK_STATE_CANCELLED``, ``TASK_STATE_FAILED``.
        """
        terminal = {
            "TASK_STATE_COMPLETED",
            "TASK_STATE_REJECTED",
            "TASK_STATE_CANCELLED",
            "TASK_STATE_FAILED",
        }
        elapsed = 0.0
        while elapsed < timeout:
            task = await self.get_task(task_id)
            if task.status in terminal:
                return task
            await asyncio.sleep(poll_interval)
            elapsed += poll_interval
        raise IdoTimeoutError(
            f"Task {task_id} did not complete within {timeout}s"
        )

    # ── Lifecycle ───────────────────────────────────────────

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._protocol.close()

    async def __aenter__(self) -> IdoClient:
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self.close()

    # ── A2A Discovery ───────────────────────────────────────

    @classmethod
    async def discover(cls, base_url: str) -> IdoClient:
        """Discover Ido via its A2A agent card — zero hardcoding.

        Fetches ``{base_url}/.well-known/agent-card.json``, extracts the
        A2A endpoint URL, and returns a fully configured :class:`IdoClient`.

        No API key or protocol selection needed — the agent card tells us
        everything. Works with any A2A-compatible framework.

        Parameters
        ----------
        base_url:
            The root URL of the Ido server, e.g. ``http://localhost:8645``.

        Returns
        -------
        IdoClient
            Configured with protocol="a2a" pointing at the discovered endpoint.

        Raises
        ------
        IdoError
            If the agent card cannot be fetched or parsed.
        """
        import httpx

        from ido_client.exceptions import IdoError

        card_url = f"{base_url.rstrip('/')}/.well-known/agent-card.json"
        async with httpx.AsyncClient(timeout=10.0) as http:
            resp = await http.get(card_url)
            if not resp.is_success:
                raise IdoError(
                    f"Agent card not found at {card_url} (HTTP {resp.status_code})"
                )
            card = AgentCard.model_validate(resp.json())

        return cls(IdoConfig(
            base_url=card.url.rstrip("/api/v1/a2a"),
            protocol="a2a",
        ))
