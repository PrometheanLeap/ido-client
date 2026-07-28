"""CrewAI — Pattern 1: Park + external poll.

Step 1  python examples/crewai/1_park_external_poll.py
          Agent sends Ido surface and parks.

Step 2  python examples/resume.py --poll \\
              --resume-script examples/crewai/_resume.py
          Polls Ido, detects completed task, resumes the same agent.

Requires:  pip install ido-client[crewai]
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
import sys

# ── Framework imports ──────────────────────────────────────
from crewai import Agent, Crew, Task, LLM
from ido_client.adapters.crewai import create_tools

# ── Shared helpers ─────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent.parent))
from _shared import get_user_prompt, get_ido_connection, get_ido_web_url, print_banner, save_session_history, get_llm_config, get_system_prompt

_SCENARIO = os.environ.get("IDO_SCENARIO", "expense")


async def main() -> None:
    # ── LLM ───────────────────────────────────────────────
    cfg = get_llm_config()
    llm = LLM(model=cfg["model"], api_key=cfg["api_key"], base_url=cfg["base_url"])

    # ── Connect Ido via CrewAI's MCP client ───────────────
    conn = get_ido_connection()
    tools = await create_tools(**conn)

    # ── Build agent ──────────────────────────────────────
    agent = Agent(
        role="Helpful Assistant",
        goal="Help users via Ido HITL surfaces.",
        backstory=get_system_prompt("park", _SCENARIO),
        tools=tools,
        llm=llm,
    )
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

    save_session_history("crewai", [
        {"role": "user", "content": user_prompt},
        {"role": "agent", "content": output},
    ])
    print(f"  Fill in the form at {get_ido_web_url()}")
    print(f"  Then run: python examples/resume.py --poll --resume-script examples/crewai/_resume.py")


if __name__ == "__main__":
    asyncio.run(main())
