"""LangChain — Pattern 1: Park + external poll.

Step 1  python examples/langchain/1_park_external_poll.py
          Agent sends Ido surface and parks. LangGraph state saved to SQLite.

Step 2  python examples/resume.py --poll \\
              --resume-script examples/langchain/_resume.py
          Polls Ido, detects the completed task, resumes the same agent
          (same thread, same graph state) via _resume.py → make_agent().

Requires:  pip install ido-client[langchain]
"""

from __future__ import annotations

import asyncio
import os
import sqlite3
from pathlib import Path
import sys

# ── Framework imports ──────────────────────────────────────
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from ido_client.adapters.langchain import create_tools

# ── Shared helpers ─────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent.parent))
from _shared import get_user_prompt, get_ido_connection, get_ido_web_url, print_banner, get_llm_config, get_system_prompt

# ── State persistence ─────────────────────────────────────
DB_PATH = "/tmp/ido_langchain.db"
THREAD_ID = "ido-session"


async def main() -> None:
    # ── LLM ───────────────────────────────────────────────
    cfg = get_llm_config()
    llm = ChatOpenAI(
        model=cfg["model"], api_key=cfg["api_key"],
        base_url=cfg["base_url"], temperature=cfg["temperature"],
    )

    # ── Connect Ido via LangChain's MCP client ────────────
    conn = get_ido_connection()
    tools = await create_tools(**conn)

    # ── Build agent ──────────────────────────────────────
    sqlite3.connect(DB_PATH).close()
    async with AsyncSqliteSaver.from_conn_string(DB_PATH) as checkpointer:
        await checkpointer.setup()
        agent = create_agent(
            model=llm, tools=tools, checkpointer=checkpointer,
            prompt=get_system_prompt("park"),
        )

        user_prompt = get_user_prompt()
        print_banner(1, "Park + external poll", "LangChain", user_prompt)

        result = await agent.ainvoke(
            {"messages": [{"role": "user", "content": user_prompt}]},
            config={"configurable": {"thread_id": THREAD_ID}},
        )

        for msg in result.get("messages", []):
            text = str(msg.content) if hasattr(msg, "content") else str(msg)
            if text and len(text) < 300:
                print(f"  Agent: {text}")

    print(f"  Fill in the form at {get_ido_web_url()}")
    print(f"  Then run: python examples/resume.py --poll --resume-script examples/langchain/_resume.py")


if __name__ == "__main__":
    asyncio.run(main())


if __name__ == "__main__":
    asyncio.run(main())
