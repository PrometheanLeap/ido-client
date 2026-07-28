"""ADK — Pattern 1: Park + external poll.

Step 1  python examples/adk/1_park_external_poll.py
          Agent sends Ido surface and parks.

Step 2  python examples/resume.py --poll \\
              --resume-script examples/adk/_resume.py
          Polls Ido, detects completed task, resumes the same agent.

Requires:  pip install ido-client[adk]
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
import sys

# ── Framework imports ──────────────────────────────────────
from google.adk import Agent
from google.adk.models import LiteLlm
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from ido_client.adapters.adk import create_toolset

# ── Shared helpers ─────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent.parent))
from _shared import get_user_prompt, get_ido_connection, get_ido_web_url, print_banner, save_session_history, get_llm_config, get_system_prompt

_SCENARIO = os.environ.get("IDO_SCENARIO", "expense")


async def main() -> None:
    # ── LLM ───────────────────────────────────────────────
    cfg = get_llm_config()
    model = LiteLlm(
        model=f"openai/{cfg['model']}",
        api_key=cfg["api_key"],
        api_base=cfg["base_url"],
    )

    # ── Connect Ido via ADK's MCP client ──────────────────
    conn = get_ido_connection()
    toolset = create_toolset(**conn)

    # ── Build agent ──────────────────────────────────────
    agent = Agent(
        name="ido_agent",
        model=model,
        instruction=get_system_prompt("park", _SCENARIO),
        tools=[toolset],
    )
    user_prompt = get_user_prompt(_SCENARIO)
    print_banner(1, "Park + external poll", "ADK", user_prompt)

    session_service = InMemorySessionService()
    session = await session_service.create_session(app_name="ido_agent", user_id="user")
    runner = Runner(app_name="ido_agent", agent=agent, session_service=session_service)

    history = []
    async for event in runner.run_async(
        user_id="user", session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part(text=user_prompt)]),
    ):
        if event.author and event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    history.append({"role": event.author, "content": part.text})
                    print(f"  Agent: {part.text[:200]}")

    save_session_history("adk", history)
    print(f"  Fill in the form at {get_ido_web_url()}")
    print(f"  Then run: python examples/resume.py --poll --resume-script examples/adk/_resume.py")


if __name__ == "__main__":
    asyncio.run(main())
