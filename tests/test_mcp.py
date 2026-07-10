"""MCP (Model Context Protocol) & library core tests.

Tests the agent-facing API: config, models, tool schemas, tool behaviours,
REST protocol (backend), and MCP protocol (JSON-RPC tool calls). These are
the tests for the surface an MCP-based LLM agent uses.
"""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from ido_client import (
    CallbackPayload,
    CreateSurfaceRequest,
    IdoClient,
    IdoConfig,
    SurfaceType,
)
from ido_client.exceptions import IdoAuthError, IdoNotFoundError, IdoValidationError
from ido_client.tools import IdoTool, IdoToolConfig

# ── Config ──────────────────────────────────────────────────


class TestConfig:
    def test_from_env_defaults(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("IDO_BASE_URL", raising=False)
        monkeypatch.delenv("IDO_API_KEY", raising=False)
        config = IdoConfig.from_env()
        assert config.base_url == "http://localhost:8645"
        assert config.api_key is None
        assert config.protocol == "rest"

    def test_from_env_custom(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("IDO_BASE_URL", "https://ido.example.com/")
        monkeypatch.setenv("IDO_API_KEY", "ido_k_test")
        monkeypatch.setenv("IDO_PROTOCOL", "a2a")
        config = IdoConfig.from_env()
        assert config.base_url == "https://ido.example.com"
        assert config.api_key == "ido_k_test"
        assert config.protocol == "a2a"

    def test_headers_include_api_key(self) -> None:
        config = IdoConfig(base_url="http://localhost:8645", api_key="ido_k_test")
        headers = config.headers()
        assert headers["X-Ido-Api-Key"] == "ido_k_test"

    def test_headers_without_api_key(self) -> None:
        config = IdoConfig(base_url="http://localhost:8645")
        headers = config.headers()
        assert "X-Ido-Api-Key" not in headers


# ── Models ───────────────────────────────────────────────────


class TestModels:
    def test_create_surface_request_to_payload(self) -> None:
        req = CreateSurfaceRequest(
            surface_type=SurfaceType.APPROVAL,
            surface_title="Test approval",
            context="Test context",
        )
        payload = req.to_payload()
        assert payload["surface_type"] == "approval"
        assert payload["surface_title"] == "Test approval"
        assert payload["context"] == "Test context"
        # None values should be dropped
        assert "user_id" not in payload
        assert "severity" not in payload

    def test_callback_payload_is_approved(self) -> None:
        payload = CallbackPayload(
            task_id="t1",
            surface_id="s1",
            status="COMPLETED",
            user_input={"reason": "looks good"},
        )
        assert payload.is_approved
        assert not payload.is_rejected

    def test_callback_payload_is_rejected(self) -> None:
        payload = CallbackPayload(
            task_id="t1",
            surface_id="s1",
            status="REJECTED",
        )
        assert payload.is_rejected
        assert not payload.is_approved


# ── REST Protocol ────────────────────────────────────────────


class TestRestProtocol:
    @respx.mock
    @pytest.mark.asyncio
    async def test_send_surface(self) -> None:
        respx.post("http://localhost:8645/api/v1/surfaces").mock(
            return_value=httpx.Response(
                201,
                json={
                    "task_id": "task-123",
                    "surface_id": "surf-456",
                    "task": {"id": "task-123"},
                    "surface": {"surface_id": "surf-456"},
                },
            )
        )
        async with IdoClient() as client:
            result = await client.send(
                CreateSurfaceRequest(
                    surface_type=SurfaceType.APPROVAL,
                    surface_title="Test",
                    context="Context",
                )
            )
            assert result.task_id == "task-123"
            assert result.surface_id == "surf-456"

    @respx.mock
    @pytest.mark.asyncio
    async def test_auth_error(self) -> None:
        respx.post("http://localhost:8645/api/v1/surfaces").mock(
            return_value=httpx.Response(401, json={"error": "Invalid API key"})
        )
        async with IdoClient() as client:
            with pytest.raises(IdoAuthError):
                await client.send(
                    CreateSurfaceRequest(
                        surface_type=SurfaceType.APPROVAL,
                        surface_title="Test",
                    )
                )

    @respx.mock
    @pytest.mark.asyncio
    async def test_validation_error(self) -> None:
        respx.post("http://localhost:8645/api/v1/surfaces").mock(
            return_value=httpx.Response(422, json={"error": "Bad payload"})
        )
        async with IdoClient() as client:
            with pytest.raises(IdoValidationError):
                await client.send(
                    CreateSurfaceRequest(
                        surface_type=SurfaceType.APPROVAL,
                        surface_title="Test",
                    )
                )

    @respx.mock
    @pytest.mark.asyncio
    async def test_get_surface(self) -> None:
        respx.get("http://localhost:8645/api/v1/surfaces/surf-1").mock(
            return_value=httpx.Response(
                200,
                json={
                    "surface_id": "surf-1",
                    "type": "approval",
                    "state": "INPUT_REQUIRED",
                    "title": "Test",
                },
            )
        )
        async with IdoClient() as client:
            surface = await client.get_surface("surf-1")
            assert surface.surface_id == "surf-1"
            assert surface.type == "approval"
            assert surface.state == "INPUT_REQUIRED"


# ── A2A Protocol ─────────────────────────────────────────────


class TestA2AProtocol:
    @respx.mock
    @pytest.mark.asyncio
    async def test_send_surface_a2a(self) -> None:
        respx.post("http://localhost:8645/api/v1/a2a").mock(
            return_value=httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "result": {
                        "task": {
                            "id": "task-a2a",
                            "surface_id": "surf-a2a",
                            "status": "TASK_STATE_INPUT_REQUIRED",
                        }
                    },
                    "id": "1",
                },
            )
        )
        config = IdoConfig(base_url="http://localhost:8645", protocol="a2a")
        async with IdoClient(config) as client:
            result = await client.send(
                CreateSurfaceRequest(
                    surface_type=SurfaceType.APPROVAL,
                    surface_title="A2A Test",
                    context="Via A2A",
                )
            )
            assert result.task_id == "task-a2a"
            assert result.surface_id == "surf-a2a"

    @respx.mock
    @pytest.mark.asyncio
    async def test_a2a_error_response(self) -> None:
        respx.post("http://localhost:8645/api/v1/a2a").mock(
            return_value=httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "error": {"code": -32601, "message": "Method not found"},
                    "id": "1",
                },
            )
        )
        config = IdoConfig(base_url="http://localhost:8645", protocol="a2a")
        async with IdoClient(config) as client:
            with pytest.raises(IdoNotFoundError):
                await client.send(
                    CreateSurfaceRequest(
                        surface_type=SurfaceType.APPROVAL,
                        surface_title="Test",
                    )
                )


# ── MCP Protocol ─────────────────────────────────────────────


class TestMcpProtocol:
    @respx.mock
    @pytest.mark.asyncio
    async def test_send_surface_mcp(self) -> None:
        # MCP requires initialize first, then tools/call
        route_init = respx.post("http://localhost:8645/api/v1/mcp").mock(
            side_effect=[
                httpx.Response(
                    200,
                    json={
                        "jsonrpc": "2.0",
                        "result": {
                            "protocolVersion": "2024-11-05",
                            "capabilities": {"tools": {}},
                            "serverInfo": {"name": "Ido", "version": "2.0.0"},
                        },
                        "id": "1",
                    },
                ),
                httpx.Response(
                    200,
                    json={
                        "jsonrpc": "2.0",
                        "result": {
                            "content": [
                                {
                                    "type": "text",
                                    "text": json.dumps({
                                        "task": {
                                            "id": "task-mcp",
                                            "surface_id": "surf-mcp",
                                        }
                                    }),
                                }
                            ]
                        },
                        "id": "2",
                    },
                ),
            ]
        )
        config = IdoConfig(base_url="http://localhost:8645", protocol="mcp")
        async with IdoClient(config) as client:
            result = await client.send(
                CreateSurfaceRequest(
                    surface_type=SurfaceType.APPROVAL,
                    surface_title="MCP Test",
                    context="Via MCP",
                )
            )
            assert result.task_id == "task-mcp"
            assert result.surface_id == "surf-mcp"
        assert route_init.call_count == 2


# ── IdoTool ──────────────────────────────────────────────────


class TestIdoTool:
    @respx.mock
    @pytest.mark.asyncio
    async def test_ido_send_task_notification(self) -> None:
        respx.post("http://localhost:8645/api/v1/surfaces").mock(
            return_value=httpx.Response(
                201,
                json={"task_id": "t1", "surface_id": "s1"},
            )
        )
        async with IdoClient() as client:
            tool = IdoTool(IdoToolConfig(client=client, resume="poll"))
            result = await tool.ido_send_task(
                surface_type="notification",
                surface_title="Build complete",
                context="The build finished successfully.",
            )
            assert result["task_id"] == "t1"
            assert "sent" in result["message"].lower() or "notification" in result["message"].lower()

    @respx.mock
    @pytest.mark.asyncio
    async def test_ido_send_task_error_returns_structured(self) -> None:
        """Errors should be returned as structured responses, not raised."""
        respx.post("http://localhost:8645/api/v1/surfaces").mock(
            return_value=httpx.Response(422, json={"error": "user_id is required"})
        )
        async with IdoClient() as client:
            tool = IdoTool(IdoToolConfig(client=client, resume="poll"))
            result = await tool.ido_send_task(
                surface_type="approval",
                surface_title="Test",
            )
            assert "error" in result
            assert result.get("retry") is True

    def test_tool_config_requires_callback_server(self) -> None:
        with pytest.raises(ValueError, match="callback_server is required"):
            IdoToolConfig(client=None, resume="callback")  # type: ignore[arg-type]

    def test_send_task_schema_has_required_fields(self) -> None:
        from ido_client.tools import SEND_TASK_SCHEMA
        schema = SEND_TASK_SCHEMA
        assert "surface_type" in schema["properties"]
        assert "surface_title" in schema["properties"]
        assert set(schema["required"]) == {"surface_type", "surface_title"}

    def test_all_tools_registered(self) -> None:
        # These 6 tools mirror the Ido MCP server exactly.
        # ido_wait_for_task and ido_send_and_park are Python-only
        # conveniences not exposed by the MCP server.
        tool_names = [t[0] for t in IdoTool.TOOLS]
        assert tool_names == [
            "ido_get_skills_guide",
            "ido_send_task",
            "ido_check_task",
            "ido_list_tasks",
            "ido_read_task",
            "ido_answer_task",
        ]
        assert len(tool_names) == 6
