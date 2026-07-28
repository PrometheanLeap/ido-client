"""LangChain — on_resume callback (loaded by examples/resume.py).

Continues the same LangGraph thread that was parked in 1_park_external_poll.py.
Uses the same make_agent() from _config.py — identical agent setup.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))  # for _config
from _shared import get_ido_connection, print_resume_banner
from _config import DB_PATH, THREAD_ID, make_agent, init_db

from ido_client import CallbackPayload, IdoClient


async def on_resume(task_id: str, payload: CallbackPayload, client: IdoClient) -> None:
    from ido_client.adapters.langchain import create_tools
    from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

    conn = get_ido_connection()
    tools = await create_tools(**conn)

    resume_msg = (
        f"The human responded to your Ido surface. "
        f"Their input: {json.dumps(payload.user_input)}. "
        f"Status: {payload.status}. Please process this and continue."
    )

    init_db()
    async with AsyncSqliteSaver.from_conn_string(DB_PATH) as checkpointer:
        await checkpointer.setup()
        agent = make_agent(tools, checkpointer, mode="resume")
        result = await agent.ainvoke(
            {"messages": [{"role": "user", "content": resume_msg}]},
            config={"configurable": {"thread_id": THREAD_ID}},
        )

    print_resume_banner("LangChain", DB_PATH, task_id, payload.user_input)
    msgs = result.get("messages", [])
    if msgs:
        print(f"  Agent: {msgs[-1].content}")

