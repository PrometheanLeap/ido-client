"""AutoGen — Pattern 3: Inline wait.

Agent sends a surface and waits inline for the human's response.
Use this for short interactions where the process can stay alive.
For production (long waits), use patterns 1/2 (park + external resume).

    python examples/autogen/3_internal_polling.py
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
    agent = make_agent(tools, mode="inline", scenario=_SCENARIO)
    user_prompt = get_user_prompt(_SCENARIO)
    print_banner(3, "Inline wait", "AutoGen", user_prompt)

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
