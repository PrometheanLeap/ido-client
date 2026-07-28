"""Shared PydanticAI agent setup — used by both park and resume scripts."""

from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from _shared import get_system_prompt, get_llm_config


def make_agent(toolset, mode: str = "park", scenario: str | None = None):
    """Build the PydanticAI agent — identical setup for park and resume.

    PydanticAI agents are stateless by default. Resume re-creates the
    same agent and injects saved conversation history as context.
    """
    from pydantic_ai import Agent
    from pydantic_ai.models.openai import OpenAIChatModel
    from pydantic_ai.providers.openai import OpenAIProvider

    cfg = get_llm_config()

    model = OpenAIChatModel(
        model_name=cfg["model"],
        provider=OpenAIProvider(base_url=cfg["base_url"], api_key=cfg["api_key"]),
    )
    return Agent(
        model=model,
        toolsets=[toolset],
        system_prompt=get_system_prompt(mode, scenario),
        model_settings={"temperature": cfg["temperature"]},
    )
