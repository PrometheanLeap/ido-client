"""AutoGen — on_resume callback (loaded by examples/resume.py).

AutoGen has no persistent graph state. Resume spins up the same agent (same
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
    from autogen_agentchat.teams import RoundRobinGroupChat
    from autogen_agentchat.conditions import TextMentionTermination
    from autogen_agentchat.messages import TextMessage
    from autogen_core import CancellationToken
    from ido_client.adapters.autogen import create_tools

    conn = get_ido_connection()
    tools = await create_tools(**conn)
    agent = make_agent(tools, mode="resume", scenario=_SCENARIO)

    team = RoundRobinGroupChat(
        [agent],
        termination_condition=TextMentionTermination("TERMINATE"),
        max_turns=5,
    )

    # Restore prior conversation context so agent genuinely resumes
    history = load_session_history("autogen")
    context = format_history_context(history)
    resume_msg = (
        f"Prior conversation context:\n{context}\n\n"
        f"The human has now responded to the Ido surface:\n"
        f"Input: {json.dumps(payload.user_input)}\n"
        f"Status: {payload.status}\n\n"
        f"Please continue from where you left off."
    )

    print_resume_banner("AutoGen", "history restored from file", task_id, payload.user_input)
    async for msg in team.run_stream(
        task=TextMessage(content=resume_msg, source="user"),
        cancellation_token=CancellationToken(),
    ):
        if hasattr(msg, "source") and msg.source == "assistant" and hasattr(msg, "content"):
            if isinstance(msg.content, str):
                print(f"  Agent: {msg.content[:300]}")

