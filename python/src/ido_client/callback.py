"""Webhook callback server for receiving Ido surface responses.

When you create a surface with a ``configuration.pushNotificationConfig.url``,
Ido will POST a :class:`~ido_client.models.CallbackPayload` to that URL when
the human responds. This module provides a lightweight FastAPI server that
listens for those callbacks and routes them to your handler.

Usage::

    from ido_client import CallbackServer, CallbackHandler, CallbackPayload

    class MyHandler(CallbackHandler):
        async def on_callback(self, payload: CallbackPayload) -> None:
            print(f"Task {payload.task_id} -> {payload.status}")

    server = CallbackServer(handler=MyHandler(), path="/callback", port=8000)
    await server.start()
    # ... later
    await server.stop()
"""

from __future__ import annotations

import abc
import asyncio
import logging

from ido_client.models import CallbackPayload

logger = logging.getLogger("ido_client.callback")

# FastAPI / uvicorn are optional — only needed when actually starting a
# CallbackServer. We import them lazily so the core library works without
# the [callback] extras installed.
FastAPI = None
Request = None
HTTPException = None
uvicorn = None


def _import_fastapi() -> None:
    """Lazily import FastAPI and uvicorn. Raises ImportError if missing."""
    global FastAPI, Request, HTTPException, uvicorn
    if FastAPI is not None:
        return
    try:
        import uvicorn as _uvicorn  # type: ignore[import-not-found]
        from fastapi import FastAPI as _FastAPI  # type: ignore[import-not-found]
        from fastapi import HTTPException as _HTTPException
        from fastapi import Request as _Request
    except ImportError as exc:  # pragma: no cover
        raise ImportError(
            "Callback server requires 'fastapi' and 'uvicorn'. "
            "Install with: pip install ido-client[callback]"
        ) from exc
    FastAPI = _FastAPI
    Request = _Request
    HTTPException = _HTTPException
    uvicorn = _uvicorn


class CallbackHandler(abc.ABC):
    """Abstract handler for Ido callback payloads.

    Implement :meth:`on_callback` to receive the parsed payload. The handler
    runs in the asyncio event loop — long work should be offloaded to a task.
    """

    @abc.abstractmethod
    async def on_callback(self, payload: CallbackPayload) -> None:
        """Called when Ido delivers a surface response callback."""

    def on_error(self, error: Exception, raw_body: bytes) -> None:  # noqa: B027
        """Called when a callback payload fails to parse. Default: log."""


class QueuedHandler(CallbackHandler):
    """A handler that pushes callbacks into an :class:`asyncio.Queue`.

    Useful for frameworks that need to ``await`` a response — the queue can be
    consumed with ``await queue.get()`` to resume a paused agent.
    """

    def __init__(self) -> None:
        self.queue: asyncio.Queue[CallbackPayload] = asyncio.Queue()

    async def on_callback(self, payload: CallbackPayload) -> None:
        await self.queue.put(payload)

    async def wait_for(self, task_id: str, timeout: float = 300.0) -> CallbackPayload:
        """Block until a callback for ``task_id`` arrives (or timeout)."""
        async with asyncio.timeout(timeout):
            while True:
                payload = await self.queue.get()
                if payload.task_id == task_id:
                    return payload
                # Put it back for other waiters
                await self.queue.put(payload)
                await asyncio.sleep(0.1)

    def on_error(self, error: Exception, raw_body: bytes) -> None:
        logger.error("Callback parse error: %s | body=%r", error, raw_body[:200])


class CallbackServer:
    """A FastAPI-based webhook server for Ido callbacks.

    Parameters
    ----------
    handler:
        The :class:`CallbackHandler` that will receive parsed payloads.
    path:
        URL path to listen on (default ``/callback``).
    host:
        Bind address (default ``0.0.0.0``).
    port:
        Port to listen on (default ``8000``).
    auth_token:
        If set, callbacks must include ``Authorization: Bearer <token>``.
    """

    def __init__(
        self,
        handler: CallbackHandler,
        *,
        path: str = "/callback",
        host: str = "0.0.0.0",
        port: int = 8000,
        auth_token: str | None = None,
    ) -> None:
        _import_fastapi()
        self.handler = handler
        self.path = path
        self.host = host
        self.port = port
        self.auth_token = auth_token
        self._app = FastAPI(title="Ido Callback Receiver")
        self._server: uvicorn.Server | None = None
        self._task: asyncio.Task | None = None
        self._setup_routes()

    def _setup_routes(self) -> None:
        @self._app.post(self.path)
        async def receive_callback(request: Request) -> dict[str, str]:
            # Auth check
            if self.auth_token:
                auth = request.headers.get("Authorization", "")
                if auth != f"Bearer {self.auth_token}":
                    raise HTTPException(status_code=401, detail="Unauthorized")

            raw = await request.body()
            try:
                import json

                data = json.loads(raw)
                payload = CallbackPayload.model_validate(data)
            except Exception as exc:
                self.handler.on_error(exc, raw)
                raise HTTPException(status_code=400, detail="Invalid payload") from exc

            # Fire and forget — respond 200 immediately
            asyncio.create_task(self.handler.on_callback(payload))
            return {"status": "received"}

        @self._app.get("/health")
        async def health() -> dict[str, str]:
            return {"status": "ok"}

    @property
    def callback_url(self) -> str:
        """The full URL Ido should call back to."""
        return f"http://{self.host}:{self.port}{self.path}"

    async def start(self) -> None:
        """Start the server in the background."""
        config = uvicorn.Config(
            self._app,
            host=self.host,
            port=self.port,
            log_level="warning",
        )
        self._server = uvicorn.Server(config)
        self._task = asyncio.create_task(self._server.serve())
        # Give the server a moment to bind
        await asyncio.sleep(0.5)

    async def stop(self) -> None:
        """Stop the server."""
        if self._server:
            self._server.should_exit = True
        if self._task:
            await self._task
            self._task = None
        self._server = None
