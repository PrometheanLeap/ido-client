"""CrewAI — Pattern 2: Park + external callback.

Agent sends an Ido surface and parks. Resume is triggered by a webhook.

Step 1  python examples/crewai/2_park_external_callback.py
          Agent sends Ido surface and parks.

Step 2  python examples/resume.py --listen \\
              --resume-script examples/crewai/_resume.py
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
    from crewai import Crew, Task
    from ido_client.adapters.crewai import create_tools

    conn = get_ido_connection()
    tools = await create_tools(**conn)
    agent = make_agent(tools, mode="park", scenario=_SCENARIO)
    user_prompt = get_user_prompt(_SCENARIO)
    print_banner(2, "Park + external callback", "CrewAI", user_prompt)

    task = Task(description=user_prompt, expected_output="Task complete.", agent=agent)
    crew = Crew(agents=[agent], tasks=[task])
    result = await crew.kickoff_async()
    history = [{"role": "assistant", "content": str(result)}]

    save_session_history("crewai", history)
    print(f"  Agent: {str(result)[:200]}")
    print(f"  Fill in the form at {get_ido_web_url()}")
    print(f"  Then run: python examples/resume.py --listen --resume-script examples/crewai/_resume.py")


if __name__ == "__main__":
    asyncio.run(main())
