"""PydanticAI — Pattern 2: Park + external callback.

Agent sends an Ido surface and parks. Resume is triggered by a webhook.

Step 1  python examples/pydanticai/2_park_external_callback.py
          Agent sends Ido surface and parks.

Step 2  python examples/resume.py --listen \\
              --resume-script examples/pydanticai/_resume.py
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
    from ido_client.adapters.pydanticai import create_toolset

    conn = get_ido_connection()
    toolset = create_toolset(**conn)
    agent = make_agent(toolset, mode="park", scenario=_SCENARIO)
    user_prompt = get_user_prompt(_SCENARIO)
    print_banner(2, "Park + external callback", "PydanticAI", user_prompt)

    history = []
    result = await agent.run(user_prompt)
    for msg in result.new_messages():
        text = str(msg)
        if text:
            history.append({"role": "assistant", "content": text})
            print(f"  Agent: {text[:200]}")

    save_session_history("pydanticai", history)
    print(f"  Fill in the form at {get_ido_web_url()}")
    print(f"  Then run: python examples/resume.py --listen --resume-script examples/pydanticai/_resume.py")


if __name__ == "__main__":
    asyncio.run(main())
