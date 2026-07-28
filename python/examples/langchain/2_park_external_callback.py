"""LangChain — Pattern 2: Park + external callback.

Agent creates a surface (with callback URL) via ido_send_and_park and exits.
A separate process listens for the webhook and resumes.

Step 1  python examples/langchain/2_park_external_callback.py
          Agent sends Ido surface and parks.

Step 2  python examples/resume.py --listen \\
              --resume-script examples/langchain/_resume.py
          Listens for Ido callback, resumes the same agent
          with the human's response.
"""

from __future__ import annotations

import asyncio
import os
import sqlite3
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from _shared import get_user_prompt, get_ido_connection, get_ido_web_url, print_banner, save_session_history
from _config import make_agent, DB_PATH, THREAD_ID

_SCENARIO = os.environ.get("IDO_SCENARIO", "expense")


async def main() -> None:
    from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
    from ido_client.adapters.langchain import create_tools

    conn = get_ido_connection()
    tools = await create_tools(**conn)
    user_prompt = get_user_prompt(_SCENARIO)
    print_banner(2, "Park + external callback", "LangChain", user_prompt)

    sqlite3.connect(DB_PATH).close()
    async with AsyncSqliteSaver.from_conn_string(DB_PATH) as checkpointer:
        await checkpointer.setup()
        agent = make_agent(tools, checkpointer, mode="park", scenario=_SCENARIO)
        result = await agent.ainvoke(
            {"messages": [{"role": "user", "content": user_prompt}]},
            config={"configurable": {"thread_id": THREAD_ID}},
        )
        msgs = result.get("messages", [])
        history = [{"role": "assistant", "content": m.content} for m in msgs if hasattr(m, "content")]
        save_session_history("langchain", history)
        if msgs:
            print(f"  Agent: {msgs[-1].content[:200]}")

    print(f"  Fill in the form at {get_ido_web_url()}")
    print(f"  Then run: python examples/resume.py --listen --resume-script examples/langchain/_resume.py")


if __name__ == "__main__":
    asyncio.run(main())
