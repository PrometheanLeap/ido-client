"""ADK — Pattern 4: Inline wait (callback transport).

With the native MCP adapter, patterns 3 and 4 are functionally identical —
the adapter handles transport internally. Use pattern 3 or 4 interchangeably
for inline waits.

    python examples/adk/4_internal_callback.py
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
    print_banner(4, "Inline wait (callback transport)", "ADK", user_prompt)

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
