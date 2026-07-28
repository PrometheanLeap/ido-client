"""PydanticAI — Pattern 5: Notification (fire-and-forget).

Agent sends a notification surface — no human response needed.

    python examples/pydanticai/5_notification.py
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
    from ido_client.adapters.pydanticai import create_toolset

    conn = get_ido_connection()
    toolset = create_toolset(**conn)
    agent = make_agent(toolset, mode="notify", scenario=_SCENARIO)
    user_prompt = get_user_prompt(_SCENARIO)
    print_banner(5, "Notification", "PydanticAI", user_prompt)

    result = await agent.run(user_prompt)
    for msg in result.new_messages():
        text = str(msg)
        if text:
            print(f"  Agent: {text[:200]}")


if __name__ == "__main__":
    asyncio.run(main())
