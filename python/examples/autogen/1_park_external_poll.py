"""AutoGen — Pattern 1: Park + external poll.

Step 1  python examples/autogen/1_park_external_poll.py
          Agent sends Ido surface and parks.

Step 2  python examples/resume.py --poll \\
              --resume-script examples/autogen/_resume.py
          Polls Ido, detects completed task, resumes the same agent.

Requires:  pip install ido-client[autogen]
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
import sys

# ── Framework imports ──────────────────────────────────────
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_agentchat.conditions import TextMentionTermination
from autogen_agentchat.messages import TextMessage
from autogen_core import CancellationToken
from autogen_ext.models.openai import OpenAIChatCompletionClient
from ido_client.adapters.autogen import create_tools

# ── Shared helpers ─────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent.parent))
from _shared import get_user_prompt, get_ido_connection, get_ido_web_url, print_banner, save_session_history, get_llm_config, get_system_prompt

_SCENARIO = os.environ.get("IDO_SCENARIO", "expense")


async def main() -> None:
    # ── LLM ───────────────────────────────────────────────
    cfg = get_llm_config()
    model_client = OpenAIChatCompletionClient(
        model=cfg["model"],
        api_key=cfg["api_key"],
        base_url=cfg["base_url"],
        model_info={
            "vision": False, "function_calling": True,
            "json_output": True, "family": "unknown", "structured_output": True,
        },
    )

    # ── Connect Ido via AutoGen's MCP client ──────────────
    conn = get_ido_connection()
    tools = await create_tools(**conn)

    # ── Build agent ──────────────────────────────────────
    agent = AssistantAgent(
        name="assistant",
        model_client=model_client,
        system_message=get_system_prompt("park", _SCENARIO),
        tools=tools,
        reflect_on_tool_use=False,
    )
    user_prompt = get_user_prompt(_SCENARIO)
    print_banner(1, "Park + external poll", "AutoGen", user_prompt)

    team = RoundRobinGroupChat(
        [agent],
        termination_condition=TextMentionTermination("TERMINATE"),
        max_turns=10,
    )
    history = []
    async for msg in team.run_stream(
        task=TextMessage(content=user_prompt, source="user"),
        cancellation_token=CancellationToken(),
    ):
        if hasattr(msg, "source") and hasattr(msg, "content"):
            history.append({"role": msg.source, "content": str(msg.content)})
            if msg.source == "assistant" and isinstance(msg.content, str):
                print(f"  Agent: {msg.content[:200]}")

    save_session_history("autogen", history)
    print(f"  Fill in the form at {get_ido_web_url()}")
    print(f"  Then run: python examples/resume.py --poll --resume-script examples/autogen/_resume.py")


if __name__ == "__main__":
    asyncio.run(main())
