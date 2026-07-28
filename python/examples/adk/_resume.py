"""ADK — on_resume callback (loaded by examples/resume.py).

ADK has no persistent graph state. Resume spins up the same agent (same
make_agent() as the park script) with the human's response injected as
context. For long-lived state, persist your own context before parking.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))  # for _config
from _shared import get_ido_connection, print_resume_banner, load_session_history, format_history_context
from _config import make_agent

from ido_client import CallbackPayload, IdoClient

_SCENARIO = os.environ.get("IDO_SCENARIO", "expense")


async def on_resume(task_id: str, payload: CallbackPayload, client: IdoClient) -> None:
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    from google.genai import types
    from ido_client.adapters.adk import create_toolset

    conn = get_ido_connection()
    toolset = create_toolset(**conn)
    agent = make_agent(toolset, mode="resume", scenario=_SCENARIO)

    session_service = InMemorySessionService()
    session = await session_service.create_session(app_name="ido_agent", user_id="user")
    runner = Runner(app_name="ido_agent", agent=agent, session_service=session_service)

    # Restore prior conversation context so agent genuinely resumes
    history = load_session_history("adk")
    context = format_history_context(history)
    resume_msg = (
        f"Prior conversation context:\n{context}\n\n"
        f"The human has now responded to the Ido surface:\n"
        f"Input: {json.dumps(payload.user_input)}\n"
        f"Status: {payload.status}\n\n"
        f"Please continue from where you left off."
    )

    print_resume_banner("ADK", "history restored from file", task_id, payload.user_input)
    async for event in runner.run_async(
        user_id="user", session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part(text=resume_msg)]),
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    print(f"  Agent: {part.text}")

