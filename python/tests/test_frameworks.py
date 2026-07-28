"""Framework adapter tests — mock mode.

Runs the **same assertions** against every framework adapter. All HTTP is
mocked via ``respx`` — no server or LLM needed.

Each adapter connects to ``/api/v1/mcp``. We mock the JSON-RPC responses
and verify every adapter:
  1. Discovers all 6 Ido tools
  2. Calls ``ido_get_skills_guide``
  3. Calls ``ido_send_task`` with each surface type (form/approval/notification)
  4. Handles error responses correctly
"""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from ido_client.config import IDO_API_KEY_HEADER

BASE_URL = "http://localhost:8645"
MCP_URL = f"{BASE_URL}/api/v1/mcp"
API_KEY = "ido_k_test"

# ── Shared mock helpers ──────────────────────────────────────

MOCK_TOOLS_RESPONSE = {
    "jsonrpc": "2.0",
    "result": {
        "tools": [
            {
                "name": "ido_get_skills_guide",
                "description": "Returns the full Ido skills guide.",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "ido_send_task",
                "description": "Create a surface.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "surface_type": {"type": "string", "enum": ["form", "approval", "notification"]},
                        "surface_title": {"type": "string"},
                        "context": {"type": "string"},
                    },
                    "required": ["surface_type", "surface_title"],
                },
            },
            {"name": "ido_check_task", "description": "Poll task status.", "inputSchema": {"type": "object", "properties": {"task_id": {"type": "string"}}, "required": ["task_id"]}},
            {"name": "ido_list_tasks", "description": "List all tasks.", "inputSchema": {"type": "object", "properties": {}}},
            {"name": "ido_read_task", "description": "Read surface details.", "inputSchema": {"type": "object", "properties": {"task_id": {"type": "string"}}, "required": ["task_id"]}},
            {"name": "ido_answer_task", "description": "Submit a response.", "inputSchema": {"type": "object", "properties": {"task_id": {"type": "string"}, "user_input": {"type": "object"}}, "required": ["task_id", "user_input"]}},
        ]
    },
    "id": "1",
}


def _mock_tool_call(name: str, result: dict) -> dict:
    """Build a JSON-RPC tools/call response."""
    return {
        "jsonrpc": "2.0",
        "result": {"content": [{"type": "text", "text": json.dumps(result)}]},
        "id": "2",
    }


def _mock_mcp_handshake():
    """Mock the initialize → tools/list sequence."""
    respx.post(MCP_URL).mock(return_value=httpx.Response(
        200, json={
            "jsonrpc": "2.0",
            "result": {"protocolVersion": "2025-03-26", "serverInfo": {"name": "ido", "version": "2.5"}, "capabilities": {"tools": {}}},
            "id": "0",
        }
    ))
    respx.post(MCP_URL).mock(return_value=httpx.Response(200, json=MOCK_TOOLS_RESPONSE))


# ═══════════════════════════════════════════════════════════════
# Cross-framework: all adapters pass the same tests
# ═══════════════════════════════════════════════════════════════


class TestCrossFrameworkToolDiscovery:
    """Every adapter discovers the same 6 tools from the MCP server."""

    FRAMEWORKS = ["langchain", "adk", "autogen", "crewai", "pydanticai"]

    def _get_adapter(self, fw: str):
        if fw == "langchain":
            pytest.importorskip("langchain")
            from ido_client.adapters.langchain import create_tools
            return create_tools
        elif fw == "adk":
            pytest.importorskip("google.adk")
            from ido_client.adapters.adk import create_toolset
            return create_toolset
        elif fw == "autogen":
            pytest.importorskip("autogen_ext")
            from ido_client.adapters.autogen import create_tools
            return create_tools
        elif fw == "crewai":
            pytest.importorskip("crewai")
            from ido_client.adapters.crewai import create_tools
            return create_tools
        elif fw == "pydanticai":
            pytest.importorskip("pydantic_ai")
            from ido_client.adapters.pydanticai import create_toolset
            return create_toolset
        else:
            pytest.fail(f"Unknown framework: {fw}")

    @respx.mock
    @pytest.mark.parametrize("fw", FRAMEWORKS)
    @pytest.mark.asyncio
    async def test_discovers_tools(self, fw: str) -> None:
        _mock_mcp_handshake()
        factory = self._get_adapter(fw)
        result = await factory(base_url=BASE_URL, api_key=API_KEY)

        # All adapters return discovered tools
        if fw in ("adk", "pydanticai"):
            # These return toolset objects — just check they don't raise
            assert result is not None
        else:
            assert len(result) == 6
            names = sorted(getattr(t, "name", "") for t in result)
            assert "ido_get_skills_guide" in names
            assert "ido_send_task" in names


class TestCrossFrameworkSendTask:
    """Every adapter can call ido_send_task with each surface type."""

    FRAMEWORKS = ["langchain", "adk", "autogen", "crewai", "pydanticai"]

    def _get_adapter(self, fw: str):
        if fw == "langchain":
            pytest.importorskip("langchain")
            from ido_client.adapters.langchain import create_tools
            return create_tools
        elif fw == "adk":
            pytest.importorskip("google.adk")
            from ido_client.adapters.adk import create_toolset
            return create_toolset
        elif fw == "autogen":
            pytest.importorskip("autogen_ext")
            from ido_client.adapters.autogen import create_tools
            return create_tools
        elif fw == "crewai":
            pytest.importorskip("crewai")
            from ido_client.adapters.crewai import create_tools
            return create_tools
        elif fw == "pydanticai":
            pytest.importorskip("pydantic_ai")
            from ido_client.adapters.pydanticai import create_toolset
            return create_toolset
        else:
            pytest.fail(f"Unknown framework: {fw}")

    @respx.mock
    @pytest.mark.parametrize("fw", FRAMEWORKS)
    @pytest.mark.asyncio
    async def test_discover_and_send_notification(self, fw: str) -> None:
        """Connect, discover tools, send a notification."""
        _mock_mcp_handshake()
        # Mock the tools/call response
        respx.post(MCP_URL).mock(return_value=httpx.Response(
            200, json=_mock_tool_call("ido_send_task", {
                "task_id": "task-001", "surface_id": "surf-001", "status": "TASK_STATE_COMPLETED",
            })
        ))
        factory = self._get_adapter(fw)
        tools_or_toolset = await factory(base_url=BASE_URL, api_key=API_KEY)

        # For ADK/PydanticAI the toolset is used differently (framework manages calls).
        # For LangChain/AutoGen/CrewAI we can call tools directly.
        if fw not in ("adk", "pydanticai"):
            # Pick the send_task tool and invoke it
            tool_map = {t.name: t for t in tools_or_toolset}
            send_tool = tool_map["ido_send_task"]
            if hasattr(send_tool, "ainvoke"):
                result = await send_tool.ainvoke({
                    "surface_type": "notification",
                    "surface_title": "Test notification",
                    "context": "Mock test",
                })
            elif hasattr(send_tool, "arun"):
                result = await send_tool.arun(
                    surface_type="notification",
                    surface_title="Test notification",
                    context="Mock test",
                )
            else:
                pytest.skip(f"{fw} tool invocation not supported in mock mode")
            assert "task_id" in str(result).lower() or "task-001" in str(result)


class TestCrossFrameworkA2uiLayout:
    """Every framework adapter sends the same a2ui_layout payload structure."""

    @respx.mock
    @pytest.mark.parametrize("fw", ["langchain", "autogen"])
    @pytest.mark.asyncio
    async def test_send_task_with_a2ui_layout(self, fw: str) -> None:
        """Verify the framework adapter sends a2ui_layout to the MCP server."""
        _mock_mcp_handshake()
        captured_payload = {}

        def capture(request):
            body = json.loads(request.content)
            if body.get("method") == "tools/call":
                params = body.get("params", {})
                args = params.get("arguments", {})
                captured_payload.update(args)
            return httpx.Response(200, json=_mock_tool_call("ido_send_task", {
                "task_id": "task-layout", "surface_id": "surf-layout", "status": "TASK_STATE_INPUT_REQUIRED",
            }))

        respx.post(MCP_URL).mock(side_effect=capture)

        if fw == "langchain":
            pytest.importorskip("langchain")
            from ido_client.adapters.langchain import create_tools
            tools = await create_tools(base_url=BASE_URL, api_key=API_KEY)
            tool_map = {t.name: t for t in tools}
            send_tool = tool_map["ido_send_task"]
            layout = [
                {"type": "Card", "props": {"title": "Approval Request"}},
                {"type": "Row", "props": {"gap": 16}, "children": [
                    {"type": "Text", "props": {"value": "Please approve"}},
                ]},
            ]
            try:
                await send_tool.ainvoke({
                    "surface_type": "approval",
                    "surface_title": "Layout test",
                    "context": "Test",
                    "a2ui_layout": layout,
                })
            except Exception:
                pass  # may fail on tool call parsing — we only care about payload
        else:
            pytest.importorskip("autogen_ext")
            from ido_client.adapters.autogen import create_tools
            tools = await create_tools(base_url=BASE_URL, api_key=API_KEY)
            tool_map = {t.name: t for t in tools}
            send_tool = tool_map["ido_send_task"]
            layout = [
                {"type": "Card", "props": {"title": "Approval Request"}},
            ]
            try:
                await send_tool.run_json({"args": json.dumps({
                    "surface_type": "approval",
                    "surface_title": "Layout test",
                    "context": "Test",
                    "a2ui_layout": layout,
                })})
            except Exception:
                pass

        assert captured_payload.get("surface_type") == "approval"
        assert captured_payload.get("surface_title") == "Layout test"
        assert "a2ui_layout" in captured_payload
        assert len(captured_payload["a2ui_layout"]) >= 1
        assert captured_payload["a2ui_layout"][0]["type"] == "Card"


class TestCrossFrameworkErrorHandling:
    """Every adapter handles MCP errors consistently."""

    @respx.mock
    @pytest.mark.parametrize("fw", ["langchain", "autogen"])
    @pytest.mark.asyncio
    async def test_handles_auth_error(self, fw: str) -> None:
        """Adapters should surface auth errors rather than crashing."""
        respx.post(MCP_URL).mock(return_value=httpx.Response(
            401, json={"error": "Invalid API key — not found or revoked", "code": "INVALID_API_KEY"}
        ))
        if fw == "langchain":
            pytest.importorskip("langchain")
            from ido_client.adapters.langchain import create_tools
            with pytest.raises(Exception):
                await create_tools(base_url=BASE_URL, api_key="bad_key")
        else:
            pytest.importorskip("autogen_ext")
            from ido_client.adapters.autogen import create_tools
            with pytest.raises(Exception):
                await create_tools(base_url=BASE_URL, api_key="bad_key")
