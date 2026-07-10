"""A2A Discovery Sample — zero hardcoding.

This sample demonstrates how any A2A-compatible framework can discover Ido
via its agent card and send messages without hardcoding URLs, API keys, or
protocol selection.

How it works:
    1. Fetch ``{IDO_BASE_URL}/.well-known/agent-card.json``
    2. Parse the agent card → get the A2A endpoint URL + capabilities
    3. Auto-configure IdoClient from the card
    4. Send a surface via the discovered A2A endpoint

Frameworks that support A2A natively (Google ADK, AutoGen) can do this
discovery automatically. For LangChain and CrewAI, ido-client handles it.

Run::

    IDO_BASE_URL=http://localhost:8645 python examples/a2a_discovery.py

No other env vars needed — the agent card provides everything.
"""

from __future__ import annotations

import asyncio
import os
import sys

from ido_client import IdoClient, CreateSurfaceRequest, SurfaceType, IdoConfig
from ido_client import AgentCard  # noqa: F401 — used in type hints / printing


async def main() -> None:
    base_url = os.environ.get("IDO_BASE_URL", "http://localhost:8645")

    print(f"\n  A2A Discovery Sample")
    print(f"  {'─'*50}")
    print(f"  Step 1: Fetching agent card from {base_url}/.well-known/agent-card.json")

    try:
        # ── Zero-hardcoding discovery ──────────────────────────
        # This single call replaces:
        #   IdoConfig(base_url=..., api_key=..., protocol="a2a")
        client = await IdoClient.discover(base_url)
    except Exception as exc:
        print(f"\n  Ido not running or agent card not available:")
        print(f"  {exc}")
        print(f"\n  Expected agent card at: {base_url}/.well-known/agent-card.json")
        print(f"  Example card:\n")
        _print_example_card(base_url)
        return

    print(f"  ✓ Discovered: {client.config.base_url}")
    print(f"  ✓ Protocol:   {client.config.protocol}")
    print(f"  ✓ A2A endpoint auto-configured — no hardcoding!\n")

    # ── Send a surface via the discovered endpoint ─────────────
    print(f"  Step 2: Sending surface via discovered A2A endpoint...")

    try:
        result = await client.send(
            CreateSurfaceRequest(
                surface_type=SurfaceType.APPROVAL,
                surface_title="A2A Discovery Test",
                context=(
                    "This surface was created using A2A agent card discovery — "
                    "no hardcoded URLs, API keys, or protocol selection."
                ),
            )
        )
        print(f"  ✓ Surface created!")
        print(f"    task_id:    {result.task_id}")
        print(f"    surface_id: {result.surface_id}")
    except Exception as exc:
        print(f"  ⚠ Send failed (may need auth): {exc}")

    await client.close()
    print(f"\n  Done. Zero hardcoding achieved.\n")


def _print_example_card(base_url: str) -> None:
    """Print the expected Ido A2A agent card format."""
    import json
    card = {
        "name": "Ido Human-in-the-Loop Gateway",
        "description": "Interrupt AI agents for human decisions — approvals, forms, notifications.",
        "url": f"{base_url}/api/v1/a2a",
        "version": "1.0.0",
        "provider": {"name": "Ido", "url": base_url},
        "capabilities": {
            "streaming": False,
            "push_notifications": True,
            "state_transition_history": True,
        },
        "skills": [
            {
                "id": "ido_send_task",
                "name": "Send Task",
                "description": "Create an approval, form, or notification surface for a human.",
                "tags": ["human-in-the-loop", "interrupt", "approval", "form"],
                "input_modes": ["text", "json"],
                "output_modes": ["text", "json"],
            },
            {
                "id": "ido_check_task",
                "name": "Check Task",
                "description": "Poll a task's status and get the human's response.",
                "tags": ["human-in-the-loop", "poll", "status"],
                "input_modes": ["text"],
                "output_modes": ["text", "json"],
            },
            {
                "id": "ido_list_tasks",
                "name": "List Tasks",
                "description": "List all tasks for the current API key.",
                "tags": ["human-in-the-loop", "list"],
            },
        ],
        "auth_schemes": [{"type": "bearer", "name": "X-Ido-Api-Key"}],
        "default_input_modes": ["text", "json"],
        "default_output_modes": ["text", "json"],
    }
    print(json.dumps(card, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
