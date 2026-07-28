"""Resume a parked agent — framework-agnostic.

This script does one thing: check Ido for completed tasks, and when it
finds one, trigger a resume callback. It works in two modes:

    --poll    Poll Ido every N seconds for completed tasks
    --listen  Start a webhook server; Ido POSTs when a human responds

Both modes call the same ``on_resume(task_id, payload)`` function, which
you provide. This script knows nothing about LangChain, CrewAI, etc. —
it just detects completed tasks and hands them to your callback.

Usage::

    # Poll mode
    python -m ido_client.examples.resume --poll

    # Listen mode (webhook)
    python -m ido_client.examples.resume --listen --port 8000

    # Custom resume callback (edit this file)
    python -m ido_client.examples.resume --poll --resume-script my_resume.py
"""

from __future__ import annotations

import argparse
import asyncio
import json
from collections.abc import Callable
from typing import Any

from ido_client import CallbackPayload, IdoClient, IdoConfig

# ── Resume callback ─────────────────────────────────────────
# Edit this function to plug in your framework's resume logic.
# By default it just prints the payload. To use a framework, point
# --resume-script at a .py file that defines its own on_resume().


async def on_resume(task_id: str, payload: CallbackPayload, client: IdoClient) -> None:
    """Called when a parked task is completed by the human.

    Override this (or pass --resume-script) to resume your agent.
    """
    print(f"\n{'='*60}")
    print(f"  Task {task_id} completed!")
    print(f"  Status: {payload.status}")
    print(f"  User input: {payload.user_input}")
    print(f"{'='*60}")
    print("\n  (Edit on_resume() or pass --resume-script to resume your agent)")


def load_resume_script(path: str) -> Callable[..., Any]:
    """Load a custom on_resume from a .py file."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("resume_script", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "on_resume"):
        raise AttributeError(f"{path} must define on_resume(task_id, payload, client)")
    return mod.on_resume


# ── Poll mode ───────────────────────────────────────────────


async def poll_for_completed(
    client: IdoClient,
    resume_fn: Callable[..., Any],
    *,
    interval: float = 2.0,
    timeout: float = 600.0,
) -> None:
    """Poll Ido for tasks that transitioned to a terminal state."""
    print(f"\n  Polling Ido every {interval}s for completed tasks...")
    seen: set[str] = set()

    # Get initial set of already-completed tasks (so we don't re-fire)
    try:
        tasks = await client.list_tasks()
        for t in tasks:
            if t.status and "COMPLETED" in t.status.upper():
                seen.add(t.task_id)
    except Exception:
        pass

    elapsed = 0.0
    while elapsed < timeout:
        await asyncio.sleep(interval)
        elapsed += interval

        try:
            tasks = await client.list_tasks()
        except Exception as exc:
            print(f"  Poll error: {exc}")
            continue

        for t in tasks:
            if t.task_id in seen:
                continue
            if not t.status:
                continue
            if "COMPLETED" not in t.status.upper() and "REJECTED" not in t.status.upper():
                continue

            seen.add(t.task_id)
            print(f"  Detected completed task: {t.task_id[:8]}...")

            # Fetch the full task to get the human's input
            full_task = await client.get_task(t.task_id)
            user_input = {}
            if full_task.artifacts and isinstance(full_task.artifacts, dict):
                user_input = full_task.artifacts

            payload = CallbackPayload(
                task_id=t.task_id,
                surface_id=t.surface_id or "",
                status=t.status,
                user_input=user_input,
            )

            await resume_fn(t.task_id, payload, client)

    print(f"  Poll timed out after {timeout}s")


# ── Listen mode (webhook) ───────────────────────────────────


async def listen_for_callbacks(
    client: IdoClient,
    resume_fn: Callable[..., Any],
    *,
    port: int = 8000,
    host: str = "0.0.0.0",
    timeout: float = 600.0,
) -> None:
    """Start a webhook server; Ido POSTs when a human responds."""
    import uvicorn
    from fastapi import FastAPI, Request

    app = FastAPI(title="Ido Resume Listener")
    received: asyncio.Queue[CallbackPayload] = asyncio.Queue()

    @app.post("/callback")
    async def callback(request: Request) -> dict[str, str]:
        body = await request.body()
        data = json.loads(body)
        payload = CallbackPayload.model_validate(data)
        await received.put(payload)
        return {"status": "received"}

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    callback_url = f"http://{host}:{port}/callback"
    print(f"\n  Listening for Ido callbacks at {callback_url}")
    print(f"  Set configuration.pushNotificationConfig.url to {callback_url}")

    config = uvicorn.Config(app, host=host, port=port, log_level="warning")
    server = uvicorn.Server(config)
    server_task = asyncio.create_task(server.serve())

    try:
        # Wait for the first callback (or timeout)
        payload = await asyncio.wait_for(received.get(), timeout=timeout)
        await resume_fn(payload.task_id, payload, client)
    except TimeoutError:
        print(f"  Timed out after {timeout}s")
    finally:
        server.should_exit = True
        await server_task


# ── CLI ─────────────────────────────────────────────────────


async def main() -> None:
    parser = argparse.ArgumentParser(description="Resume parked Ido agents")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--poll", action="store_true", help="Poll Ido for completed tasks")
    mode.add_argument("--listen", action="store_true", help="Listen for webhook callbacks")
    parser.add_argument("--port", type=int, default=8000, help="Webhook port (listen mode)")
    parser.add_argument(
        "--host", type=str, default="0.0.0.0", help="Webhook bind address (listen mode)"
    )
    parser.add_argument("--interval", type=float, default=2.0, help="Poll interval in seconds")
    parser.add_argument("--timeout", type=float, default=600.0, help="Max wait time in seconds")
    parser.add_argument("--resume-script", type=str, help="Python file with on_resume() function")
    args = parser.parse_args()

    client = IdoClient(IdoConfig.from_env())

    resume_fn = on_resume
    if args.resume_script:
        resume_fn = load_resume_script(args.resume_script)

    if args.poll:
        await poll_for_completed(client, resume_fn, interval=args.interval, timeout=args.timeout)
    elif args.listen:
        await listen_for_callbacks(
            client, resume_fn, host=args.host, port=args.port, timeout=args.timeout
        )

    await client.close()


if __name__ == "__main__":
    asyncio.run(main())
