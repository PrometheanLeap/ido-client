"""PydanticAI — Pattern 1: Park + external poll.

Step 1  python examples/pydanticai/1_park_external_poll.py
          Agent sends Ido surface and parks.

Step 2  python examples/resume.py --poll \\
              --resume-script examples/pydanticai/_resume.py
          Polls Ido, detects completed task, resumes the same agent
          (same make_agent() from _config.py) with the human's response.

Requires:  pip install ido-client[pydanticai]
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
import sys

# ── Framework imports ──────────────────────────────────────
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
from ido_client.adapters.pydanticai import create_toolset

# ── Shared helpers ─────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent.parent))
from _shared import get_user_prompt, get_ido_connection, get_ido_web_url, print_banner, save_session_history, get_llm_config, get_system_prompt

_SCENARIO = os.environ.get("IDO_SCENARIO", "expense")


async def main() -> None:
    # ── LLM ───────────────────────────────────────────────
    cfg = get_llm_config()
    model = OpenAIChatModel(
        model_name=cfg["model"],
        provider=OpenAIProvider(base_url=cfg["base_url"], api_key=cfg["api_key"]),
    )

    # ── Connect Ido via PydanticAI's MCP client ───────────
    conn = get_ido_connection()
    toolset = create_toolset(**conn)

    # ── Build agent ──────────────────────────────────────
    agent = Agent(
        model=model,
        toolsets=[toolset],
        system_prompt=get_system_prompt("park", _SCENARIO),
        model_settings={"temperature": cfg["temperature"]},
    )
    user_prompt = get_user_prompt(_SCENARIO)
    print_banner(1, "Park + external poll", "PydanticAI", user_prompt)

    history = []
    result = await agent.run(user_prompt)
    for msg in result.new_messages():
        text = str(msg)
        if text:
            history.append({"role": "assistant", "content": text})
            print(f"  Agent: {text[:200]}")

    save_session_history("pydanticai", history)
    print(f"  Fill in the form at {get_ido_web_url()}")
    print(f"  Then run: python examples/resume.py --poll --resume-script examples/pydanticai/_resume.py")


if __name__ == "__main__":
    asyncio.run(main())
