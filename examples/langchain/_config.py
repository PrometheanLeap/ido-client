"""Shared LangChain agent setup — used by both park and resume scripts.

Both 1_park_external_poll.py and _resume.py call make_agent() with the same
THREAD_ID so LangGraph loads and continues the same conversation graph.
"""

from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from _shared import get_llm_config, get_system_prompt

# State persistence — LangGraph saves the full conversation graph here.
# For production replace with a durable store (Postgres, Redis, etc.)
DB_PATH = "/tmp/ido_langchain.db"
THREAD_ID = "ido-session"
TASK_ID_FILE = "/tmp/ido_langchain_task_id.txt"


def make_llm():
    from langchain_openai import ChatOpenAI
    cfg = get_llm_config()
    return ChatOpenAI(model=cfg["model"], api_key=cfg["api_key"], base_url=cfg["base_url"], temperature=cfg["temperature"])


def make_agent(tools, checkpointer, mode: str = "park", scenario: str | None = None):
    """Build the LangChain ReAct agent.

    Pass ``checkpointer`` for stateful park/resume patterns (patterns 1/2);
    pass ``None`` for inline patterns (3/4/5) that run to completion.
    """
    from langgraph.prebuilt import create_react_agent
    return create_react_agent(
        model=make_llm(),
        tools=tools,
        prompt=get_system_prompt(mode, scenario),
        checkpointer=checkpointer,
    )
