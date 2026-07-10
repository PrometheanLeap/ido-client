"""AutoGen — Pattern 2: Park + external callback.

Agent sends an Ido surface and parks. Resume is triggered by a webhook.

Step 1  python examples/autogen/2_park_external_callback.py
          Agent sends Ido surface and parks.

Step 2  python examples/resume.py --listen \\
              --resume-script examples/autogen/_resume.py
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
    from autogen_agentchat.conditions import TextMentionTermination
    from autogen_agentchat.messages import TextMessage
    from autogen_agentchat.teams import RoundRobinGroupChat
    from autogen_core import CancellationToken
    from ido_client.adapters.autogen import create_tools

    conn = get_ido_connection()
    tools = await create_tools(**conn)
    agent = make_agent(tools, mode="park", scenario=_SCENARIO)
    user_prompt = get_user_prompt(_SCENARIO)
    print_banner(2, "Park + external callback", "AutoGen", user_prompt)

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
        if hasattr(msg, "source") and msg.source == "assistant" and hasattr(msg, "content"):
            if isinstance(msg.content, str):
                history.append({"role": msg.source, "content": msg.content})
                print(f"  Agent: {msg.content[:200]}")

    save_session_history("autogen", history)
    print(f"  Fill in the form at {get_ido_web_url()}")
    print(f"  Then run: python examples/resume.py --listen --resume-script examples/autogen/_resume.py")


if __name__ == "__main__":
    asyncio.run(main())
