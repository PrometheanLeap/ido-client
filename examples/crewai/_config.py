"""Shared CrewAI agent setup — used by both park and resume scripts."""

from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from _shared import get_system_prompt, get_llm_config


def make_llm():
    from crewai import LLM
    cfg = get_llm_config()
    return LLM(model=cfg["model"], api_key=cfg["api_key"], base_url=cfg["base_url"])


def make_agent(tools, mode: str = "park", scenario: str | None = None):
    """Build the CrewAI agent — identical setup for park and resume.

    Note: CrewAI has no persistent graph state. Resume re-creates the same
    agent and injects the saved conversation history as context.
    """
    from crewai import Agent

    return Agent(
        role="Helpful Assistant",
        goal="Help users via Ido HITL surfaces.",
        backstory=get_system_prompt(mode, scenario),
        tools=tools,
        llm=make_llm(),
    )
