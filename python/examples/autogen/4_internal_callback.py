"""AutoGen — Pattern 4: Inline wait (callback transport).

With the native MCP adapter, patterns 3 and 4 are functionally identical —
the adapter handles transport internally. Use pattern 3 or 4 interchangeably
for inline waits.

    python examples/autogen/4_internal_callback.py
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
    print_banner(4, "Inline wait (callback transport)", "AutoGen", user_prompt)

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
