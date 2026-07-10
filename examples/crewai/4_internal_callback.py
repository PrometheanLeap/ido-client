"""CrewAI — Pattern 4: Inline wait (callback transport).

With the native MCP adapter, patterns 3 and 4 are functionally identical —
the adapter handles transport internally. Use pattern 3 or 4 interchangeably
for inline waits.

    python examples/crewai/4_internal_callback.py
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
    agent = make_agent(tools, mode="inline", scenario=_SCENARIO)
    user_prompt = get_user_prompt(_SCENARIO)
    print_banner(4, "Inline wait (callback transport)", "CrewAI", user_prompt)

    task = Task(description=user_prompt, expected_output="Task complete.", agent=agent)
    crew = Crew(agents=[agent], tasks=[task])
    result = await crew.kickoff_async()
    print(f"  Agent: {str(result)[:200]}")


if __name__ == "__main__":
    asyncio.run(main())
