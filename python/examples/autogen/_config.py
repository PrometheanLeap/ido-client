"""Shared AutoGen agent setup — used by both park and resume scripts."""

from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from _shared import get_system_prompt, get_llm_config


def make_model_client():
    from autogen_ext.models.openai import OpenAIChatCompletionClient
    cfg = get_llm_config()
    return OpenAIChatCompletionClient(
        model=cfg["model"],
        api_key=cfg["api_key"],
        base_url=cfg["base_url"],
        model_info={
            "vision": False,
            "function_calling": True,
            "json_output": True,
            "family": "unknown",
            "structured_output": True,
        },
    )


def make_agent(tools, mode: str = "park", scenario: str | None = None):
    """Build the AutoGen agent — identical setup for park and resume.

    Note: AutoGen has no persistent graph state. Resume re-creates the same
    agent and injects the saved conversation history as context.
    """
    from autogen_agentchat.agents import AssistantAgent

    return AssistantAgent(
        name="assistant",
        model_client=make_model_client(),
        system_message=get_system_prompt(mode, scenario),
        tools=tools,
        reflect_on_tool_use=False,
    )
