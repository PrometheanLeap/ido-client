"""LangChain — Pattern 5: Notification (fire-and-forget).

Agent sends a notification surface — no human response needed.

    python examples/langchain/5_notification.py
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
    from ido_client.adapters.langchain import create_tools

    conn = get_ido_connection()
    tools = await create_tools(**conn)
    user_prompt = get_user_prompt(_SCENARIO)
    print_banner(5, "Notification", "LangChain", user_prompt)

    agent = make_agent(tools, None, mode="notify", scenario=_SCENARIO)
    result = await agent.ainvoke({"messages": [{"role": "user", "content": user_prompt}]})
    msgs = result.get("messages", [])
    if msgs:
        print(f"  Agent: {msgs[-1].content[:200]}")


if __name__ == "__main__":
    asyncio.run(main())
