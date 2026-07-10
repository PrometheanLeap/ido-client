"""Shared ADK agent setup — used by both park and resume scripts."""

from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from _shared import get_system_prompt, get_llm_config


def make_model():
    from google.adk.models import LiteLlm
    cfg = get_llm_config()
    return LiteLlm(
        model=f"openai/{cfg['model']}",
        api_key=cfg["api_key"],
        api_base=cfg["base_url"],
    )


def make_agent(toolset, mode: str = "park", scenario: str | None = None):
    """Build the ADK agent — identical setup for park and resume.

    Note: ADK has no persistent graph state. Resume re-creates the same
    agent and injects the saved conversation history as context.
    """
    from google.adk import Agent

    return Agent(
        name="ido_agent",
        model=make_model(),
        instruction=get_system_prompt(mode, scenario),
        tools=[toolset],
    )
