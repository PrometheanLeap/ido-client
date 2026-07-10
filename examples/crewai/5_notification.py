"""CrewAI — Pattern 5: Notification (fire-and-forget).

Agent sends a notification surface — no human response needed.

    python examples/crewai/5_notification.py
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
    from crewai import Crew, Task
    from ido_client.adapters.crewai import create_tools

    conn = get_ido_connection()
    tools = await create_tools(**conn)
    agent = make_agent(tools, mode="notify", scenario=_SCENARIO)
    user_prompt = get_user_prompt(_SCENARIO)
    print_banner(5, "Notification", "CrewAI", user_prompt)

    task = Task(description=user_prompt, expected_output="Task complete.", agent=agent)
    crew = Crew(agents=[agent], tasks=[task])
    result = await crew.kickoff_async()
    print(f"  Agent: {str(result)[:200]}")


if __name__ == "__main__":
    asyncio.run(main())
