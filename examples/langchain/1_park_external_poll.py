"""LangChain — Pattern 1: Park + external poll.

Step 1  python examples/langchain/1_park_external_poll.py
          Agent sends Ido surface and parks. LangGraph state saved to SQLite.

Step 2  python examples/resume.py --poll \\
              --resume-script examples/langchain/_resume.py
          Polls Ido, detects the completed task, resumes the same agent
          (same thread, same graph state) via _resume.py → make_agent().
"""

from __future__ import annotations

import asyncio
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from _shared import get_user_prompt, get_ido_connection, get_ido_web_url, print_banner
from _config import DB_PATH, THREAD_ID, make_agent, init_db


async def main() -> None:
    from ido_client.adapters.langchain import create_tools
    from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

    conn = get_ido_connection()
    tools = await create_tools(**conn)
    user_prompt = get_user_prompt()
    print_banner(1, "Park + external poll", "LangChain", user_prompt)

    init_db()
    async with AsyncSqliteSaver.from_conn_string(DB_PATH) as checkpointer:
        await checkpointer.setup()
        agent = make_agent(tools, checkpointer, mode="park")
        await agent.ainvoke(
            {"messages": [{"role": "user", "content": user_prompt}]},
            config={"configurable": {"thread_id": THREAD_ID}},
        )

    print(f"  Parked — graph state saved to {DB_PATH} (thread={THREAD_ID})")
    print(f"  Fill in the form at {get_ido_web_url()}")
    print(f"  Then run: python examples/resume.py --poll --resume-script examples/langchain/_resume.py")


if __name__ == "__main__":
    asyncio.run(main())
