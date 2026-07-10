"""AutoGen — Pattern 1: Park + external poll.

Step 1  python examples/autogen/1_park_external_poll.py
          Agent sends Ido surface and parks.

Step 2  python examples/resume.py --poll \\
              --resume-script examples/autogen/_resume.py
          Polls Ido, detects completed task, resumes the same agent
          (same make_agent() from _config.py) with the human's response.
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
    from autogen_agentchat.teams import RoundRobinGroupChat
    from autogen_agentchat.conditions import TextMentionTermination
    from autogen_agentchat.messages import TextMessage
    from autogen_core import CancellationToken
    from ido_client.adapters.autogen import create_tools

    conn = get_ido_connection()
    tools = await create_tools(**conn)
    agent = make_agent(tools, mode="park", scenario=_SCENARIO)
    user_prompt = get_user_prompt(_SCENARIO)
    print_banner(1, "Park + external poll", "AutoGen", user_prompt)

    team = RoundRobinGroupChat(
        [agent],
        termination_condition=TextMentionTermination("TERMINATE"),
        max_turns=10,
    )
    history = []
    async for msg in team.run_stream(
        task=TextMessage(content=user_prompt, source="user"),
        cancellation_token=CancellationToken(),
    ):
        if hasattr(msg, "source") and hasattr(msg, "content"):
            history.append({"role": msg.source, "content": str(msg.content)})
            if msg.source == "assistant" and isinstance(msg.content, str):
                print(f"  Agent: {msg.content[:200]}")

    # Save history before process exits so _resume.py can restore context
    save_session_history("autogen", history)
    print(f"  Fill in the form at {get_ido_web_url()}")
    print(f"  Then run: python examples/resume.py --poll --resume-script examples/autogen/_resume.py")


if __name__ == "__main__":
    asyncio.run(main())
