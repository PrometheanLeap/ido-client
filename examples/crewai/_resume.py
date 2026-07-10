"""CrewAI — on_resume callback (loaded by examples/resume.py).

CrewAI has no persistent graph state. Resume spins up the same agent (same
make_agent() as the park script) with the human's response injected as
context. For long-lived state, persist your own context before parking.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from _shared import get_ido_connection, print_resume_banner, load_session_history, format_history_context
from _config import make_agent

from ido_client import CallbackPayload, IdoClient

_SCENARIO = os.environ.get("IDO_SCENARIO", "expense")


async def on_resume(task_id: str, payload: CallbackPayload, client: IdoClient) -> None:
    from crewai import Crew, Task
    from ido_client.adapters.crewai import create_tools

    conn = get_ido_connection()
    tools = await create_tools(**conn)
    agent = make_agent(tools, mode="resume", scenario=_SCENARIO)

    # Restore prior conversation context so agent genuinely resumes
    history = load_session_history("crewai")
    context = format_history_context(history)
    resume_msg = (
        f"Prior conversation context:\n{context}\n\n"
        f"The human has now responded to the Ido surface:\n"
        f"Input: {json.dumps(payload.user_input)}\n"
        f"Status: {payload.status}\n\n"
        f"Please continue from where you left off."
    )

    task = Task(
        description=resume_msg,
        expected_output="A helpful response after processing the human's input.",
        agent=agent,
    )
    crew = Crew(agents=[agent], tasks=[task])

    print_resume_banner("CrewAI", "history restored from file", task_id, payload.user_input)
    result = await crew.kickoff_async()
    print(f"  Agent: {str(result)[:300]}")



async def on_resume(task_id: str, payload: CallbackPayload, client: IdoClient) -> None:
    state = None
    resume_path = ""
    if Path(RESUME_FILE_JSON).exists():
        resume_path = RESUME_FILE_JSON
        with open(resume_path) as f:
            state = json.load(f)
    elif Path(RESUME_FILE_PKL).exists():
        resume_path = RESUME_FILE_PKL
        with open(resume_path, "rb") as f:
            state = pickle.load(f)

    if state is None:
        print("  [CrewAI] No resume state found")
        return

    try:
        from crewai import Agent, Crew, Task

        from ido_client import IdoToolConfig
        from ido_client.adapters.crewai import create_tools

        from crewai import LLM

        tools = create_tools(IdoToolConfig(client=client, resume="poll"))
        llm = LLM(
            model=os.environ.get("LLM_MODEL", "deepseek-v4-pro"),
            api_key=os.environ.get("DEEPSEEK_API_KEY", os.environ.get("OPENAI_API_KEY", "")),
            base_url=os.environ.get("LLM_BASE_URL", "https://api.deepseek.com/v1"),
        )
        agent = Agent(
            role="Helpful Assistant",
            goal="Help the user by processing their response.",
            backstory=get_system_prompt("resume"),
            tools=tools,
            llm=llm,
        )
        resume_text = (
            f"The human responded to your Ido form. "
            f"Here is what they provided: {json.dumps(payload.user_input)}. "
            f"Decision: {payload.status}. "
            f"Original task: {state.get('task_description', '')}. "
            f"Please process their response and continue helping."
        )
        task = Task(
            description=resume_text,
            expected_output="The final answer after processing the human's response.",
            agent=agent,
        )
        crew = Crew(agents=[agent], tasks=[task])
        result = await crew.kickoff_async()
        print_resume_banner("CrewAI", resume_path, state.get("crew_name", ""), task_id, payload.user_input)
        print(f"  Agent: {result}")
        print(f"{'='*60}\n")
        for f in (RESUME_FILE_JSON, RESUME_FILE_PKL):
            if Path(f).exists():
                os.remove(f)
    except ImportError:
        print("  [CrewAI] crewai not installed")
    except Exception as exc:
        print(f"  [CrewAI] Error: {exc}")
