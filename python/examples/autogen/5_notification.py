"""AutoGen — Pattern 5: Notification (fire-and-forget).

Agent sends a notification surface — no human response needed.

    python examples/autogen/5_notification.py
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
    from autogen_agentchat.messages import TextMessage
    from autogen_agentchat.teams import RoundRobinGroupChat
    from autogen_core import CancellationToken
    from ido_client.adapters.autogen import create_tools

    conn = get_ido_connection()
    tools = await create_tools(**conn)
    agent = make_agent(tools, mode="notify", scenario=_SCENARIO)
    user_prompt = get_user_prompt(_SCENARIO)
    print_banner(5, "Notification", "AutoGen", user_prompt)

    team = RoundRobinGroupChat([agent], max_turns=10)
    async for msg in team.run_stream(
        task=TextMessage(content=user_prompt, source="user"),
        cancellation_token=CancellationToken(),
    ):
        if hasattr(msg, "source") and msg.source == "assistant" and hasattr(msg, "content"):
            if isinstance(msg.content, str):
                print(f"  Agent: {msg.content[:200]}")


if __name__ == "__main__":
    asyncio.run(main())
