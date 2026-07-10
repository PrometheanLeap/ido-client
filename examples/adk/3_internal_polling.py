"""ADK — Pattern 3: Inline wait.

Agent sends a surface and waits inline for the human's response.
Use this for short interactions where the process can stay alive.
For production (long waits), use patterns 1/2 (park + external resume).

    python examples/adk/3_internal_polling.py
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from _shared import get_user_prompt, get_ido_connection, print_banner
from _config import make_agent

_SCENARIO = os.environ.get("IDO_SCENARIO", "expense")


async def main() -> None:
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    from google.genai import types
    from ido_client.adapters.adk import create_toolset

    conn = get_ido_connection()
    toolset = create_toolset(**conn)
    agent = make_agent(toolset, mode="inline", scenario=_SCENARIO)
    user_prompt = get_user_prompt(_SCENARIO)
    print_banner(3, "Inline wait", "ADK", user_prompt)

    session_service = InMemorySessionService()
    session = await session_service.create_session(app_name="ido_agent", user_id="user")
    runner = Runner(app_name="ido_agent", agent=agent, session_service=session_service)

    async for event in runner.run_async(
        user_id="user", session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part(text=user_prompt)]),
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    print(f"  Agent: {part.text[:200]}")


if __name__ == "__main__":
    asyncio.run(main())
