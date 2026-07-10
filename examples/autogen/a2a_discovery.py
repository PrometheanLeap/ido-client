"""AutoGen: A2A Discovery — the framework handles everything.

AutoGen's ``A2AAgent`` auto-resolves ``/.well-known/agent-card.json`` from
any base URL. You pass the base URL — AutoGen fetches the card, extracts
the A2A endpoint, configures auth, discovers skills.

All you provide: a base URL and an API key. Everything else is automatic.

Run::

    IDO_BASE_URL=http://localhost:8645 \
    IDO_API_KEY=ido_k_... \
    IDO_CALLBACK_PORT=8000 \
    python examples/autogen/a2a_discovery.py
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
    print_banner("A2A", "Auto-discovery + Callback", "AutoGen", user_prompt)

    if not api_key:
        print(f"  ⚠ IDO_API_KEY is required for A2A auth.\n")
        return

    # ── Step 1: AutoGen auto-discovers Ido ────────────────────
    # AutoGen's A2AAgent auto-resolves /.well-known/agent-card.json
    # from the base URL. No manual card fetch needed.
    print(f"  Step 1: AutoGen auto-discovers Ido from {base_url}...")

    try:
        from autogen_ext.tools.a2a import A2AAgent  # type: ignore[import-not-found]

        ido_agent = A2AAgent(
            name="IdoGateway",
            agent_card_url=base_url,  # AutoGen resolves /.well-known/agent-card.json
            api_key=api_key,
            description="Human-in-the-loop gateway — auto-discovered via A2A.",
        )
        print(f"  ✓ AutoGen discovered Ido and configured A2A agent")
        print(f"    (agent card auto-fetched, endpoint auto-resolved)")

    except ImportError:
        print(f"  ✗ autogen-ext not installed → pip install autogen-ext[a2a]")
        return

    # ── Step 2: Start callback webhook ────────────────────────
    print(f"\n  Step 2: Starting callback webhook on :{callback_port}...")
    callback_queue: asyncio.Queue[dict] = asyncio.Queue()
    webhook_task = asyncio.create_task(_run_webhook(callback_port, callback_queue))
    await asyncio.sleep(0.5)
    callback_url = f"http://localhost:{callback_port}/callback"
    print(f"  ✓ Webhook ready: {callback_url}")

    # ── Step 3: Send task via AutoGen A2A team ────────────────
    print(f"\n  Step 3: Sending task via AutoGen A2A team...")

    try:
        from autogen_agentchat.agents import AssistantAgent
        from autogen_agentchat.teams import RoundRobinGroupChat
        from autogen_agentchat.messages import TextMessage
        from autogen_core import CancellationToken

        assistant = AssistantAgent(
            name="assistant",
            model_client=os.environ.get("LLM_MODEL", "deepseek-v4-pro"),
            system_message=(
                "You are a helpful assistant. Use the IdoGateway A2A agent to "
                "send an approval surface with a callback URL. The callback is "
                f"at {callback_url} — include it in pushNotificationConfig."
            ),
            tools=[],
        )

        team = RoundRobinGroupChat([assistant, ido_agent])
        task_text = (
            f"{user_prompt}\n\n"
            f"Use IdoGateway. Send an approval with title 'A2A Auto-Discovery Test' "
            f"and callback URL {callback_url}."
        )

        result = await team.run(
            task=TextMessage(content=task_text, source="user"),
            cancellation_token=CancellationToken(),
        )

        print(f"  ✓ Task sent via AutoGen A2A team")
        for msg in result.messages:
            if hasattr(msg, "content") and msg.source != "user":
                print(f"    {msg.source}: {str(msg.content)[:200]}...")

    except ImportError:
        print(f"  ✗ autogen-agentchat not installed")
        webhook_task.cancel()
        return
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
