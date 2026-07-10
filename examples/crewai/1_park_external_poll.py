"""CrewAI — Pattern 1: Park + external poll.

Step 1  python examples/crewai/1_park_external_poll.py
          Agent sends Ido surface and parks.

Step 2  python examples/resume.py --poll \\
              --resume-script examples/crewai/_resume.py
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
    from crewai import Crew, Task
    from ido_client.adapters.crewai import create_tools

    conn = get_ido_connection()
    tools = await create_tools(**conn)
    agent = make_agent(tools, mode="park", scenario=_SCENARIO)
    user_prompt = get_user_prompt(_SCENARIO)
    print_banner(1, "Park + external poll", "CrewAI", user_prompt)

    task = Task(
        description=user_prompt,
        expected_output="Confirmation the Ido surface was created and parked.",
        agent=agent,
    )
    crew = Crew(agents=[agent], tasks=[task])
    result = await crew.kickoff_async()
    output = str(result)
    print(f"  Agent: {output[:200]}")

    # Save what we can so _resume.py has context
    save_session_history("crewai", [
        {"role": "user", "content": user_prompt},
        {"role": "agent", "content": output},
    ])
    print(f"  Fill in the form at {get_ido_web_url()}")
    print(f"  Then run: python examples/resume.py --poll --resume-script examples/crewai/_resume.py")


if __name__ == "__main__":
    asyncio.run(main())
