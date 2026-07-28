"""ADK — Pattern 2: Park + external callback.

Agent sends an Ido surface and parks. Resume is triggered by a webhook.

Step 1  python examples/adk/2_park_external_callback.py
          Agent sends Ido surface and parks.

Step 2  python examples/resume.py --listen \\
              --resume-script examples/adk/_resume.py
          Listens for Ido callback, resumes the same agent
          with the human's response.
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from _shared import get_user_prompt, get_ido_connection, get_ido_web_url, print_banner, save_session_history
from _config import make_agent

_SCENARIO = os.environ.get("IDO_SCENARIO", "expense")


async def main() -> None:
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    from google.genai import types
    from ido_client.adapters.adk import create_toolset

    conn = get_ido_connection()
    toolset = create_toolset(**conn)
    agent = make_agent(toolset, mode="park", scenario=_SCENARIO)
    user_prompt = get_user_prompt(_SCENARIO)
    print_banner(2, "Park + external callback", "ADK", user_prompt)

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
    print(f"  Then run: python examples/resume.py --listen --resume-script examples/adk/_resume.py")


if __name__ == "__main__":
    asyncio.run(main())
