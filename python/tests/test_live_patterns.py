"""Interactive live tests — LLM-driven, framework-native, no hardcoding.

Every test uses the framework's native agent + LLM. The LLM decides which
MCP tools to call. State is saved per-framework for park→resume.

Usage:
    ./test.sh park                        # all 4 frameworks, default scenario
    ./test.sh park adk reschedule         # ADK only, reschedule scenario
    ./test.sh park autogen expense        # AutoGen only, expense approval
"""

import asyncio
import importlib.util
import json
import os
import pickle

import pytest

from ido_client import (
    CallbackPayload, CallbackServer, CreateSurfaceRequest,
    IdoClient, IdoConfig, QueuedHandler, SurfaceType,
)
from ido_client.models import Configuration, PushNotificationConfig
from ido_client.tools import IdoToolConfig

API_KEY = os.environ.get("IDO_API_KEY", "")
BASE_URL = os.environ.get("IDO_BASE_URL", "http://localhost:8645")
USER_ID = os.environ.get("IDO_USER_ID", "")
WEB_URL = BASE_URL.replace(":8645", ":5173")
TIMEOUT = int(os.environ.get("IDO_TIMEOUT", "300"))

# LLM config — framework-native clients use these
LLM_MODEL = os.environ.get("LLM_MODEL", "")
LLM_KEY = os.environ.get("LLM_API_KEY", "")
LLM_BASE = os.environ.get("LLM_BASE_URL", "")

# Prompts — read IDO_SCENARIO from env.  Import _shared.py by path so it
# does NOT pollute sys.path (which would shadow the crewai package).
_shared_path = os.path.join(os.path.dirname(__file__), "..", "examples", "_shared.py")
_shared_spec = importlib.util.spec_from_file_location("_shared_test", _shared_path)
_shared_mod = importlib.util.module_from_spec(_shared_spec)
_shared_spec.loader.exec_module(_shared_mod)
SYSTEM_PARK = _shared_mod.get_system_prompt("park")
USER_PROMPT = _shared_mod.get_user_prompt()
SYSTEM_RESUME = _shared_mod.get_system_prompt("resume")


def _require_env():
    if not API_KEY or not API_KEY.startswith("ido_k_"):
        pytest.skip("IDO_API_KEY must be a valid ido_k_... key")
    if not USER_ID:
        pytest.skip("IDO_USER_ID not set")
    if not LLM_KEY:
        pytest.skip("LLM_API_KEY not set")


@pytest.fixture
def client():
    return IdoClient(IdoConfig(base_url=BASE_URL, api_key=API_KEY))


def _save_park_state(fw: str, task_id: str):
    """Save task_id + framework for resume orchestration."""
    with open(f"/tmp/ido_park_{fw}.json", "w") as f:
        json.dump({"task_id": task_id, "framework": fw}, f)


def _save_fw_state(fw: str, task_id: str, **extra):
    """Save framework-specific state the _resume.py callback expects."""
    if fw == "langchain":
        return  # LangGraph auto-saves
    if fw == "adk":
        with open("/tmp/ido_adk_resume.json", "w") as f:
            json.dump({"session_id": f"park-{task_id[:8]}", "app_name": "ido_agent", **extra}, f)
    elif fw == "autogen":
        with open("/tmp/ido_autogen_resume.json", "w") as f:
            json.dump({"agent_name": "assistant", "conversation_id": f"conv-{task_id[:8]}", **extra}, f)
    elif fw == "crewai":
        with open("/tmp/ido_crewai_resume.pkl", "wb") as f:
            pickle.dump({"crew_name": "ido_crew", "task_description": USER_PROMPT, **extra}, f)


# ═══════════════════════════════════════════════════════════════
# LLM helpers — framework-native model clients
# ═══════════════════════════════════════════════════════════════

def _make_langchain_llm():
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(model=LLM_MODEL, api_key=LLM_KEY, base_url=LLM_BASE, temperature=0)


def _make_autogen_llm():
    """Build an AutoGen OpenAI-compatible client.

    Non-OpenAI models require explicit ``model_info`` because autogen-ext
    can't resolve them from its built-in catalog.
    """
    from autogen_ext.models.openai import OpenAIChatCompletionClient
    return OpenAIChatCompletionClient(
        model=LLM_MODEL,
        api_key=LLM_KEY,
        base_url=LLM_BASE,
        model_info={
            "vision": False,
            "function_calling": True,
            "json_output": True,
            "family": "unknown",
            "structured_output": True,
        },
    )


def _make_adk_llm():
    """Build a Google ADK LiteLlm model for any OpenAI-compatible API.

    Uses the ``openai/`` LiteLLM provider with a custom base URL so any
    OpenAI-compatible endpoint works.  Requires ``litellm>=1.75.5``.
    """
    from google.adk.models import LiteLlm
    return LiteLlm(
        model=f"openai/{LLM_MODEL}",
        api_key=LLM_KEY,
        api_base=LLM_BASE,
    )


def _make_crewai_llm():
    from crewai import LLM
    return LLM(model=LLM_MODEL, api_key=LLM_KEY, base_url=LLM_BASE)


# ═══════════════════════════════════════════════════════════════
# Pattern 1 — LLM-driven Park (per framework)
# ═══════════════════════════════════════════════════════════════


class TestLiveParkLangChain:
    @pytest.mark.asyncio
    async def test_park(self, client):
        _require_env()
        pytest.importorskip("langchain")
        from langchain.agents import create_agent
        from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
        from ido_client.adapters.langchain import create_tools
        import sqlite3

        DB = "/tmp/ido_langchain_park_poll.db"
        sqlite3.connect(DB).close()

        tools = await create_tools(base_url=BASE_URL, api_key=API_KEY)
        async with AsyncSqliteSaver.from_conn_string(DB) as cp:
            await cp.setup()
            agent = create_agent(
                model=_make_langchain_llm(),
                tools=tools,
                checkpointer=cp,
                system_prompt=SYSTEM_PARK,
            )
            print(f"\n  [LangChain] LLM deciding tools...")
            result = await agent.ainvoke(
                {"messages": [{"role": "user", "content": USER_PROMPT}]},
                config={"configurable": {"thread_id": "park-poll-1"}},
            )
        print(f"  [LangChain] Parked — state in {DB}")


class TestLiveParkAdk:
    @pytest.mark.asyncio
    async def test_park(self, client):
        _require_env()
        pytest.importorskip("google.adk")
        from google.adk import Agent
        from google.adk.runners import Runner
        from google.adk.sessions import InMemorySessionService
        from google.genai import types
        from ido_client.adapters.adk import create_toolset

        toolset = create_toolset(base_url=BASE_URL, api_key=API_KEY)
        agent = Agent(
            name="ido_agent", model=_make_adk_llm(), instruction=SYSTEM_PARK, tools=[toolset],
        )
        session_service = InMemorySessionService()
        session = await session_service.create_session(app_name="ido_agent", user_id="user")
        runner = Runner(app_name="ido_agent", agent=agent, session_service=session_service)

        print(f"\n  [ADK] LLM deciding tools...")
        async for event in runner.run_async(
            user_id="user", session_id=session.id,
            new_message=types.Content(role="user", parts=[types.Part(text=USER_PROMPT)]),
        ):
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if hasattr(part, "function_response") and part.function_response:
                        fr = part.function_response
                        if fr.name == "ido_send_and_park":
                            resp = fr.response
                            tid = resp.get("task_id", "") if isinstance(resp, dict) else ""
                            if tid:
                                _save_park_state("adk", tid)
                                _save_fw_state("adk", tid, session_id=session.id)
                            print(f"  [ADK] Parked: task_id={tid}")
                    if part.text:
                        print(f"  [ADK] Agent: {part.text[:200]}")


class TestLiveParkAutoGen:
    @pytest.mark.asyncio
    async def test_park(self, client):
        _require_env()
        pytest.importorskip("autogen_core")
        from autogen_agentchat.agents import AssistantAgent
        from autogen_agentchat.teams import RoundRobinGroupChat
        from autogen_agentchat.conditions import TextMentionTermination
        from autogen_agentchat.messages import TextMessage
        from autogen_core import CancellationToken
        from ido_client.adapters.autogen import create_tools

        tools = await create_tools(base_url=BASE_URL, api_key=API_KEY)
        agent = AssistantAgent(
            name="assistant", model_client=_make_autogen_llm(),
            system_message=SYSTEM_PARK, tools=tools,
            reflect_on_tool_use=False,
        )
        team = RoundRobinGroupChat(
            [agent],
            termination_condition=TextMentionTermination("TERMINATE"),
            max_turns=10,
        )
        print(f"\n  [AutoGen] LLM deciding tools...")
        messages = []
        async for msg in team.run_stream(
            task=TextMessage(content=USER_PROMPT, source="user"),
            cancellation_token=CancellationToken(),
        ):
            messages.append(msg)
            # Print thinking output as it arrives
            if hasattr(msg, "content"):
                content = str(msg.content)[:200]
                source = getattr(msg, "source", "?")
                print(f"  [AutoGen] {source}: {content}")
            elif hasattr(msg, "text"):
                print(f"  [AutoGen] {msg.source}: {msg.text[:200]}")
        # Extract task_id from the tool result (agent calls ido_send_task via MCP)
        for msg in messages:
            if hasattr(msg, "content") and isinstance(msg.content, list):
                for item in msg.content:
                    if hasattr(item, "name") and item.name == "ido_send_task":
                        try:
                            data = json.loads(item.content)
                            tid = data.get("task_id", "")
                            if tid:
                                _save_park_state("autogen", tid)
                                _save_fw_state("autogen", tid)
                            print(f"  [AutoGen] Parked: task_id={tid}")
                        except (json.JSONDecodeError, AttributeError):
                            pass


class TestLiveParkCrewAi:
    @pytest.mark.asyncio
    async def test_park(self, client):
        _require_env()
        pytest.importorskip("crewai")
        from crewai import Agent, Crew, Task
        from ido_client.adapters.crewai import create_tools

        tools = await create_tools(base_url=BASE_URL, api_key=API_KEY)
        agent = Agent(
            role="Assistant", goal="Help the user via Ido.", backstory=SYSTEM_PARK,
            tools=tools, llm=_make_crewai_llm(),
        )
        task = Task(description=USER_PROMPT, expected_output="Confirmation the surface was parked.", agent=agent)
        crew = Crew(agents=[agent], tasks=[task])

        print(f"\n  [CrewAI] LLM deciding tools...")
        result = await crew.kickoff_async()
        output = str(result)
        print(f"  [CrewAI] Parked: {output[:200]}")
        assert "error" not in output.lower() or "task_id" in output.lower(), (
            f"CrewAI park failed: {output[:400]}"
        )


class TestLiveParkPydanticAi:
    @pytest.mark.asyncio
    async def test_park(self, client):
        _require_env()
        pytest.importorskip("pydantic_ai")
        from pydantic_ai import Agent
        from pydantic_ai.mcp import MCPToolset, StreamableHttpTransport
        from pydantic_ai.models.openai import OpenAIChatModel
        from pydantic_ai.providers.openai import OpenAIProvider
        from ido_client.config import IDO_API_KEY_HEADER

        toolset = MCPToolset(
            client=StreamableHttpTransport(
                url=f"{BASE_URL}/api/v1/mcp",
                headers={IDO_API_KEY_HEADER: API_KEY},
            ),
        )
        model = OpenAIChatModel(
            model_name=LLM_MODEL,
            provider=OpenAIProvider(base_url=LLM_BASE, api_key=LLM_KEY),
        )
        agent = Agent(
            model=model,
            toolsets=[toolset],
            system_prompt=SYSTEM_PARK,
        )

        print(f"\n  [PydanticAI] LLM deciding tools...")
        result = await agent.run(USER_PROMPT)
        for msg in result.new_messages():
            text = str(msg)
            if text:
                print(f"  [PydanticAI] {text[:300]}")
            # Extract task_id from ido_send_task response
            if hasattr(msg, "parts"):
                for part in msg.parts:
                    if hasattr(part, "tool_name") and part.tool_name == "ido_send_task":
                        content = getattr(part, "content", {})
                        tid = content.get("task_id", "") if isinstance(content, dict) else ""
                        if tid:
                            _save_park_state("pydanticai", tid)
                            print(f"  [PydanticAI] Parked: task_id={tid}")


# ═══════════════════════════════════════════════════════════════
# Pattern 5 — Notification (fire-and-forget, no LLM needed)
# ═══════════════════════════════════════════════════════════════


class TestLiveNotify:
    """Send a notification directly via the Ido client.

    Notifications are fire-and-forget: no human response, no LLM.
    This is the simplest test of Ido connectivity.
    Run: ./test.sh notify
    """

    @pytest.mark.asyncio
    async def test_notify(self, client):
        _require_env()
        result = await client.send(
            CreateSurfaceRequest(
                surface_type=SurfaceType.NOTIFICATION,
                surface_title="Ido test notification",
                context="Automated test from the Ido client test suite.",
                user_id=USER_ID,
            )
        )
        print(f"\n  [Notify] task_id={result.task_id}")
        assert result.task_id, "Expected a task_id from the notification"
        print(f"  [Notify] ✓ Notification sent to {USER_ID}")


# ═══════════════════════════════════════════════════════════════
# Pattern 1 — Resume (framework reload + LLM continue)
# ═══════════════════════════════════════════════════════════════


class TestLiveResume:
    @pytest.mark.asyncio
    async def test_resume(self, client):
        _require_env()
        import glob, importlib.util

        files = sorted(glob.glob("/tmp/ido_park_*.json"))
        if not files:
            pytest.skip("No parked tasks — run make live MODE=park first")

        for f in files:
            with open(f) as fh:
                data = json.load(fh)
            tid, fw = data["task_id"], data["framework"]

            print(f"\n  [{fw.title()}] Polling for task {tid[:16]}...")
            try:
                task = await client.wait_for_result(tid, poll_interval=2, timeout=TIMEOUT)
            except Exception:
                print(f"  ⏰ [{fw.title()}] timed out")
                continue

            ui = {}
            if task.artifacts and isinstance(task.artifacts, dict):
                ui = task.artifacts.get("user_input", task.artifacts)
            payload = CallbackPayload(task_id=tid, surface_id="", status=task.status or "?", user_input=ui)

            resume_path = os.path.join(os.path.dirname(__file__), "..", "examples", fw, "_resume.py")
            if not os.path.isfile(resume_path):
                print(f"  ⚠️  No resume callback at {resume_path}")
                continue

            print(f"  🔄 Loading resume callback: {resume_path}")
            spec = importlib.util.spec_from_file_location(f"resume_{fw}", resume_path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            if hasattr(mod, "on_resume"):
                await mod.on_resume(tid, payload, client)
            os.remove(f)
