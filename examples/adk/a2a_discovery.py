"""ADK: A2A Discovery — the framework handles everything.

Google ADK's ``A2AClient`` auto-resolves ``/.well-known/agent-card.json``
from any base URL. You pass the base URL — ADK does the rest: fetches the
card, extracts the A2A endpoint, configures auth, discovers skills.

All you provide: a base URL and an API key. Everything else is automatic.

Run::

    IDO_BASE_URL=http://localhost:8645 \
    IDO_API_KEY=ido_k_... \
    IDO_CALLBACK_PORT=8000 \
    python examples/adk/a2a_discovery.py
"""

from __future__ import annotations

import asyncio
import json
import os
import sys

import importlib.util, os
_shared_spec = importlib.util.spec_from_file_location("_shared", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_shared.py"))
_shared = importlib.util.module_from_spec(_shared_spec)
_shared_spec.loader.exec_module(_shared)
get_user_prompt = _shared.get_user_prompt
get_ido_web_url = _shared.get_ido_web_url
print_banner = _shared.print_banner


async def main() -> None:
    base_url = os.environ.get("IDO_BASE_URL", "http://localhost:8645").rstrip("/")
    api_key = os.environ.get("IDO_API_KEY", "")
    callback_port = int(os.environ.get("IDO_CALLBACK_PORT", "8000"))

    user_prompt = get_user_prompt()
    print_banner("A2A", "Auto-discovery + Callback", "ADK", user_prompt)

    if not api_key:
        print(f"  ⚠ IDO_API_KEY is required for A2A auth.\n")
        return

    # ── Step 1: ADK auto-discovers Ido ────────────────────────
    # ADK's A2AClient auto-resolves /.well-known/agent-card.json
    # from the base URL. No manual card fetch needed.
    print(f"  Step 1: ADK auto-discovers Ido from {base_url}...")

    try:
        from google.adk.a2a.client import A2AClient  # type: ignore[import-not-found]

        a2a_client = A2AClient(
            agent_card_url=base_url,  # ADK resolves /.well-known/agent-card.json
            auth_headers={"X-Ido-Api-Key": api_key},
        )
        print(f"  ✓ ADK discovered Ido and configured A2A client")
        print(f"    (agent card auto-fetched, endpoint auto-resolved)")

    except ImportError:
        print(f"  ✗ google-adk[a2a] not installed → pip install google-adk[a2a]")
        return

    # ── Step 2: Start callback webhook ────────────────────────
    print(f"\n  Step 2: Starting callback webhook on :{callback_port}...")
    callback_queue: asyncio.Queue[dict] = asyncio.Queue()
    webhook_task = asyncio.create_task(_run_webhook(callback_port, callback_queue))
    await asyncio.sleep(0.5)
    callback_url = f"http://localhost:{callback_port}/callback"
    print(f"  ✓ Webhook ready: {callback_url}")

    # ── Step 3: Send via A2A with callback ────────────────────
    print(f"\n  Step 3: Sending A2A message with callback URL...")

    try:
        result = await a2a_client.send_message({
            "surface_type": "approval",
            "surface_title": "A2A Auto-Discovery Test",
            "context": "Sent via ADK native A2A — auto-discovered, callback-driven.",
            "configuration": {
                "pushNotificationConfig": {"url": callback_url, "token": api_key}
            },
        })
        task_id = result.get("task", {}).get("id", "")
        print(f"  ✓ Surface created: task_id={task_id}")
    except Exception as exc:
        print(f"  ✗ Send failed: {exc}")
        webhook_task.cancel()
        return

    # ── Step 4: Wait for callback (no polling) ────────────────
    print(f"\n  Step 4: Waiting for callback...")
    print(f"  Fill in the form at {get_ido_web_url()}")
    print(f"  Ido will POST to {callback_url} when done.\n")

    try:
        payload = await asyncio.wait_for(callback_queue.get(), timeout=600.0)
        print(f"  ✓ Callback received!")
        print(f"    Status:     {payload.get('status')}")
        print(f"    User input: {json.dumps(payload.get('user_input', {}))}")
    except TimeoutError:
        print(f"  ⏰ Timed out")

    webhook_task.cancel()
    try:
        await webhook_task
    except asyncio.CancelledError:
        pass
    print(f"\n  Done.\n")


async def _run_webhook(port: int, queue: asyncio.Queue[dict]) -> None:
    from fastapi import FastAPI, Request
    app = FastAPI()

    @app.post("/callback")
    async def callback(request: Request) -> dict:
        await queue.put(await request.json())
        return {"status": "received"}

    import uvicorn
    await uvicorn.Server(uvicorn.Config(
        app, host="0.0.0.0", port=port, log_level="warning"
    )).serve()


if __name__ == "__main__":
    asyncio.run(main())
