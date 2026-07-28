"""A2A (Agent-to-Agent) protocol tests.

Tests the full A2A JSON-RPC lifecycle: agent A interrupts, agent B (human)
responds, agent A resumes. Uses ``respx`` to mock Ido's A2A endpoint.

These tests are **framework-agnostic** — the A2A protocol doesn't care
whether the agent is built with LangChain, ADK, AutoGen, or CrewAI. All
frameworks use the same ``POST /api/v1/a2a`` JSON-RPC interface.

Lifecycle tested:
    1. ``message/send``     — Agent A creates a surface (interrupts)
    2. ``tasks/get``        — Agent A polls for the human's response
    3. ``tasks/list``       — Agent A lists all pending tasks
    4. ``tasks/cancel``     — Agent A cancels a pending request
    5. End-to-end:          — send → poll → complete → read result
"""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from ido_client import (
    CreateSurfaceRequest,
    IdoClient,
    IdoConfig,
    SurfaceType,
    Task,
)
from ido_client.exceptions import (
    IdoAuthError,
    IdoNotFoundError,
    IdoProtocolError,
    IdoValidationError,
)
from ido_client.protocols import A2AProtocol

A2A_URL = "http://localhost:8645/api/v1/a2a"
A2A_CONFIG = IdoConfig(base_url="http://localhost:8645", protocol="a2a")


def _a2a_response(result: dict, req_id: str = "1") -> dict:
    """Build a valid A2A JSON-RPC success response."""
    return {"jsonrpc": "2.0", "result": result, "id": req_id}


def _a2a_error(code: int, message: str, req_id: str = "1") -> dict:
    """Build a valid A2A JSON-RPC error response."""
    return {"jsonrpc": "2.0", "error": {"code": code, "message": message}, "id": req_id}


# ── message/send ─────────────────────────────────────────────


class TestA2AMessageSend:
    """Agent A creates a surface via A2A JSON-RPC message/send."""

    @respx.mock
    @pytest.mark.asyncio
    async def test_send_approval_surface(self) -> None:
        """Create an approval surface and get back task/surface IDs."""
        respx.post(A2A_URL).mock(
            return_value=httpx.Response(
                200,
                json=_a2a_response({
                    "task": {
                        "id": "task-001",
                        "surface_id": "surf-001",
                        "status": "TASK_STATE_INPUT_REQUIRED",
                    }
                }),
            )
        )
        async with IdoClient(A2A_CONFIG) as client:
            result = await client.send(
                CreateSurfaceRequest(
                    surface_type=SurfaceType.APPROVAL,
                    surface_title="Deploy to production?",
                    context="PR #142 ready to merge",
                )
            )
        assert result.task_id == "task-001"
        assert result.surface_id == "surf-001"

    @respx.mock
    @pytest.mark.asyncio
    async def test_send_form_surface_with_schema(self) -> None:
        """Create a form surface with an inputs_schema."""
        respx.post(A2A_URL).mock(
            return_value=httpx.Response(
                200,
                json=_a2a_response({
                    "task": {
                        "id": "task-002",
                        "surface_id": "surf-002",
                        "status": "TASK_STATE_INPUT_REQUIRED",
                    }
                }),
            )
        )
        async with IdoClient(A2A_CONFIG) as client:
            result = await client.send(
                CreateSurfaceRequest(
                    surface_type=SurfaceType.FORM,
                    surface_title="Enter build params",
                    context="Provide parameters for the CI build.",
                    inputs_schema={
                        "properties": {
                            "branch": {"type": "string"},
                            "environment": {"type": "string", "enum": ["staging", "production"]},
                        },
                        "required": ["branch"],
                    },
                )
            )
        assert result.task_id == "task-002"

    @respx.mock
    @pytest.mark.asyncio
    async def test_send_notification_surface(self) -> None:
        """Notification surfaces are fire-and-forget."""
        respx.post(A2A_URL).mock(
            return_value=httpx.Response(
                200,
                json=_a2a_response({
                    "task": {
                        "id": "task-003",
                        "surface_id": "surf-003",
                        "status": "TASK_STATE_INPUT_REQUIRED",
                    }
                }),
            )
        )
        async with IdoClient(A2A_CONFIG) as client:
            result = await client.send(
                CreateSurfaceRequest(
                    surface_type=SurfaceType.NOTIFICATION,
                    surface_title="Build complete",
                    context="CI build #42 succeeded.",
                )
            )
        assert result.task_id == "task-003"


# ── tasks/get — poll a task's status ─────────────────────────


class TestA2ATasksGet:
    """Agent A polls a task's status via A2A JSON-RPC tasks/get."""

    @respx.mock
    @pytest.mark.asyncio
    async def test_get_task_input_required(self) -> None:
        """Task is still waiting for the human."""
        respx.post(A2A_URL).mock(
            return_value=httpx.Response(
                200,
                json=_a2a_response({
                    "id": "task-010",
                    "surface_id": "surf-010",
                    "status": "TASK_STATE_INPUT_REQUIRED",
                }),
            )
        )
        async with IdoClient(A2A_CONFIG) as client:
            task = await client.get_task("task-010")
        assert task.task_id == "task-010"
        assert task.status == "TASK_STATE_INPUT_REQUIRED"

    @respx.mock
    @pytest.mark.asyncio
    async def test_get_task_completed_with_artifacts(self) -> None:
        """Task completed — human responded with data."""
        respx.post(A2A_URL).mock(
            return_value=httpx.Response(
                200,
                json=_a2a_response({
                    "id": "task-011",
                    "surface_id": "surf-011",
                    "status": "TASK_STATE_COMPLETED",
                    "artifacts": {"user_input": {"branch": "main", "env": "staging"}},
                }),
            )
        )
        async with IdoClient(A2A_CONFIG) as client:
            task = await client.get_task("task-011")
        assert task.status == "TASK_STATE_COMPLETED"
        assert task.artifacts == {"user_input": {"branch": "main", "env": "staging"}}

    @respx.mock
    @pytest.mark.asyncio
    async def test_get_task_rejected(self) -> None:
        """Human rejected the surface."""
        respx.post(A2A_URL).mock(
            return_value=httpx.Response(
                200,
                json=_a2a_response({
                    "id": "task-012",
                    "surface_id": "surf-012",
                    "status": "TASK_STATE_REJECTED",
                    "reason": "Not now",
                }),
            )
        )
        async with IdoClient(A2A_CONFIG) as client:
            task = await client.get_task("task-012")
        assert task.status == "TASK_STATE_REJECTED"
        assert task.reason == "Not now"

    @respx.mock
    @pytest.mark.asyncio
    async def test_get_task_not_found(self) -> None:
        """Task ID doesn't exist — server returns method-not-found or empty."""
        respx.post(A2A_URL).mock(
            return_value=httpx.Response(
                200,
                json=_a2a_error(-32601, "Task not found"),
            )
        )
        async with IdoClient(A2A_CONFIG) as client:
            with pytest.raises(IdoNotFoundError):
                await client.get_task("nonexistent")


# ── tasks/list — list all tasks ──────────────────────────────


class TestA2ATasksList:
    """Agent A lists all tasks via A2A JSON-RPC tasks/list."""

    @respx.mock
    @pytest.mark.asyncio
    async def test_list_tasks_returns_array(self) -> None:
        respx.post(A2A_URL).mock(
            return_value=httpx.Response(
                200,
                json=_a2a_response([
                    {"id": "task-a", "surface_id": "surf-a", "status": "TASK_STATE_INPUT_REQUIRED"},
                    {"id": "task-b", "surface_id": "surf-b", "status": "TASK_STATE_COMPLETED"},
                ]),
            )
        )
        async with IdoClient(A2A_CONFIG) as client:
            tasks = await client.list_tasks()
        assert len(tasks) == 2
        assert tasks[0].task_id == "task-a"
        assert tasks[1].task_id == "task-b"

    @respx.mock
    @pytest.mark.asyncio
    async def test_list_tasks_empty(self) -> None:
        respx.post(A2A_URL).mock(
            return_value=httpx.Response(200, json=_a2a_response([]))
        )
        async with IdoClient(A2A_CONFIG) as client:
            tasks = await client.list_tasks()
        assert tasks == []


# ── tasks/cancel — cancel a task ─────────────────────────────


class TestA2ATasksCancel:
    """Agent A cancels a pending task via A2A JSON-RPC tasks/cancel."""

    @respx.mock
    @pytest.mark.asyncio
    async def test_cancel_task(self) -> None:
        respx.post(A2A_URL).mock(
            return_value=httpx.Response(
                200,
                json=_a2a_response({"cancelled": True, "task_id": "task-020"}),
            )
        )
        async with IdoClient(A2A_CONFIG) as client:
            result = await client.cancel_task("task-020")
        assert result["cancelled"] is True


# ── A2A error handling ──────────────────────────────────────


class TestA2AErrors:
    """Error responses from the A2A JSON-RPC layer."""

    @respx.mock
    @pytest.mark.asyncio
    async def test_invalid_params_error(self) -> None:
        """Server returns -32602 Invalid params."""
        respx.post(A2A_URL).mock(
            return_value=httpx.Response(
                200,
                json=_a2a_error(-32602, "Invalid params: missing surface_type"),
            )
        )
        async with IdoClient(A2A_CONFIG) as client:
            with pytest.raises(IdoValidationError):
                await client.send(
                    CreateSurfaceRequest(
                        surface_type=SurfaceType.APPROVAL,
                        surface_title="Test",
                    )
                )

    @respx.mock
    @pytest.mark.asyncio
    async def test_internal_error(self) -> None:
        """Server returns -32603 Internal error."""
        respx.post(A2A_URL).mock(
            return_value=httpx.Response(
                200,
                json=_a2a_error(-32603, "Internal server error"),
            )
        )
        async with IdoClient(A2A_CONFIG) as client:
            with pytest.raises(IdoValidationError):
                await client.send(
                    CreateSurfaceRequest(
                        surface_type=SurfaceType.APPROVAL,
                        surface_title="Test",
                    )
                )

    @respx.mock
    @pytest.mark.asyncio
    async def test_http_auth_error(self) -> None:
        """HTTP 401 before JSON-RPC layer — auth failure."""
        respx.post(A2A_URL).mock(
            return_value=httpx.Response(401, json={"error": "Unauthorized"})
        )
        async with IdoClient(A2A_CONFIG) as client:
            with pytest.raises(IdoAuthError):
                await client.send(
                    CreateSurfaceRequest(
                        surface_type=SurfaceType.APPROVAL,
                        surface_title="Test",
                    )
                )


# ── End-to-end lifecycle ────────────────────────────────────


class TestA2ALifecycle:
    """Full A2A lifecycle: send → poll → complete → read result."""

    @respx.mock
    @pytest.mark.asyncio
    async def test_full_lifecycle_approval_approved(self) -> None:
        """Agent A sends approval → human approves → Agent A reads result."""
        # Step 1: message/send — create the surface
        # Step 2: tasks/get — poll until completed
        respx.post(A2A_URL).mock(
            side_effect=[
                # Step 1: message/send
                httpx.Response(
                    200,
                    json=_a2a_response({
                        "task": {
                            "id": "task-lifecycle",
                            "surface_id": "surf-lifecycle",
                            "status": "TASK_STATE_INPUT_REQUIRED",
                        }
                    }, "1"),
                ),
                # Step 2: tasks/get — human responded
                httpx.Response(
                    200,
                    json=_a2a_response({
                        "id": "task-lifecycle",
                        "surface_id": "surf-lifecycle",
                        "status": "TASK_STATE_COMPLETED",
                        "artifacts": {"user_input": {"approved": True}, "decision": "approved"},
                    }, "2"),
                ),
            ]
        )
        async with IdoClient(A2A_CONFIG) as client:
            # Send
            result = await client.send(
                CreateSurfaceRequest(
                    surface_type=SurfaceType.APPROVAL,
                    surface_title="Deploy?",
                    context="Deploy PR #142 to production?",
                )
            )
            assert result.task_id == "task-lifecycle"
            assert result.surface_id == "surf-lifecycle"

            # Poll (simulates human responding between calls)
            task = await client.get_task("task-lifecycle")
            assert task.status == "TASK_STATE_COMPLETED"
            assert task.artifacts is not None

    @respx.mock
    @pytest.mark.asyncio
    async def test_full_lifecycle_approval_rejected(self) -> None:
        """Agent A sends approval → human rejects."""
        respx.post(A2A_URL).mock(
            side_effect=[
                httpx.Response(
                    200,
                    json=_a2a_response({
                        "task": {
                            "id": "task-reject",
                            "surface_id": "surf-reject",
                            "status": "TASK_STATE_INPUT_REQUIRED",
                        }
                    }, "1"),
                ),
                httpx.Response(
                    200,
                    json=_a2a_response({
                        "id": "task-reject",
                        "surface_id": "surf-reject",
                        "status": "TASK_STATE_REJECTED",
                        "reason": "Not safe to deploy now",
                    }, "2"),
                ),
            ]
        )
        async with IdoClient(A2A_CONFIG) as client:
            result = await client.send(
                CreateSurfaceRequest(
                    surface_type=SurfaceType.APPROVAL,
                    surface_title="Deploy?",
                    context="Deploy to production?",
                )
            )
            task = await client.get_task(result.task_id)
            assert task.status == "TASK_STATE_REJECTED"
            assert task.reason == "Not safe to deploy now"

    @respx.mock
    @pytest.mark.asyncio
    async def test_full_lifecycle_multiple_tasks(self) -> None:
        """Agent A sends two surfaces, lists both, polls each."""
        respx.post(A2A_URL).mock(
            side_effect=[
                # message/send task-1
                httpx.Response(
                    200,
                    json=_a2a_response({
                        "task": {"id": "multi-1", "surface_id": "s1", "status": "TASK_STATE_INPUT_REQUIRED"}
                    }, "1"),
                ),
                # message/send task-2
                httpx.Response(
                    200,
                    json=_a2a_response({
                        "task": {"id": "multi-2", "surface_id": "s2", "status": "TASK_STATE_INPUT_REQUIRED"}
                    }, "2"),
                ),
                # tasks/list — both completed
                httpx.Response(
                    200,
                    json=_a2a_response([
                        {"id": "multi-1", "surface_id": "s1", "status": "TASK_STATE_COMPLETED"},
                        {"id": "multi-2", "surface_id": "s2", "status": "TASK_STATE_REJECTED"},
                    ], "3"),
                ),
                # tasks/get multi-1
                httpx.Response(
                    200,
                    json=_a2a_response({
                        "id": "multi-1", "surface_id": "s1",
                        "status": "TASK_STATE_COMPLETED",
                        "artifacts": {"user_input": {"name": "Alice"}},
                    }, "4"),
                ),
                # tasks/get multi-2
                httpx.Response(
                    200,
                    json=_a2a_response({
                        "id": "multi-2", "surface_id": "s2",
                        "status": "TASK_STATE_REJECTED",
                        "reason": "No",
                    }, "5"),
                ),
            ]
        )
        async with IdoClient(A2A_CONFIG) as client:
            # Send two surfaces
            r1 = await client.send(
                CreateSurfaceRequest(surface_type=SurfaceType.FORM, surface_title="Form A", context="Ctx")
            )
            r2 = await client.send(
                CreateSurfaceRequest(surface_type=SurfaceType.APPROVAL, surface_title="Approval B", context="Ctx")
            )
            assert r1.task_id == "multi-1"
            assert r2.task_id == "multi-2"

            # List all
            tasks = await client.list_tasks()
            assert len(tasks) == 2
            assert tasks[0].status == "TASK_STATE_COMPLETED"
            assert tasks[1].status == "TASK_STATE_REJECTED"

            # Get each
            t1 = await client.get_task("multi-1")
            t2 = await client.get_task("multi-2")
            assert t1.status == "TASK_STATE_COMPLETED"
            assert t2.status == "TASK_STATE_REJECTED"


# ── JSON-RPC compliance ─────────────────────────────────────


class TestA2AJsonRpc:
    """Verify the A2A protocol produces valid JSON-RPC 2.0 requests."""

    @respx.mock
    @pytest.mark.asyncio
    async def test_request_has_correct_jsonrpc_fields(self) -> None:
        """Every A2A request must include jsonrpc, method, params, id."""
        last_request: dict = {}

        def capture(request: httpx.Request) -> httpx.Response:
            nonlocal last_request
            last_request = json.loads(request.content)
            return httpx.Response(
                200,
                json=_a2a_response({
                    "task": {"id": "t", "surface_id": "s", "status": "TASK_STATE_INPUT_REQUIRED"}
                }),
            )

        respx.post(A2A_URL).mock(side_effect=capture)

        async with IdoClient(A2A_CONFIG) as client:
            await client.send(
                CreateSurfaceRequest(
                    surface_type=SurfaceType.APPROVAL,
                    surface_title="Test",
                )
            )

        assert last_request["jsonrpc"] == "2.0"
        assert last_request["method"] == "message/send"
        assert "params" in last_request
        assert "id" in last_request
        assert isinstance(last_request["id"], str)

    @respx.mock
    @pytest.mark.asyncio
    async def test_request_payload_passes_surface_data(self) -> None:
        """The params object contains the full surface payload."""
        last_params: dict = {}

        def capture(request: httpx.Request) -> httpx.Response:
            nonlocal last_params
            last_params = json.loads(request.content)["params"]
            return httpx.Response(
                200,
                json=_a2a_response({
                    "task": {"id": "t", "surface_id": "s", "status": "TASK_STATE_INPUT_REQUIRED"}
                }),
            )

        respx.post(A2A_URL).mock(side_effect=capture)

        async with IdoClient(A2A_CONFIG) as client:
            await client.send(
                CreateSurfaceRequest(
                    surface_type=SurfaceType.FORM,
                    surface_title="User Info",
                    context="Please fill in your details.",
                    user_id="user@example.com",
                    inputs_schema={"properties": {"name": {"type": "string"}}},
                )
            )

        assert last_params["surface_type"] == "form"
        assert last_params["surface_title"] == "User Info"
        assert last_params["context"] == "Please fill in your details."
        assert last_params["user_id"] == "user@example.com"
        assert "inputs_schema" in last_params


# ── A2A protocol is framework-agnostic ───────────────────────


class TestA2AFrameworkAgnostic:
    """A2A tests apply to all frameworks — the protocol is the same."""

    def test_all_frameworks_use_same_a2a_endpoint(self) -> None:
        """LangChain, ADK, AutoGen, and CrewAI all use POST /api/v1/a2a."""
        # The A2A protocol is a single HTTP endpoint — any framework
        # that configures IdoClient(protocol="a2a") uses the same path.
        protocol = A2AProtocol(A2A_CONFIG)
        assert protocol._endpoint.endswith("/api/v1/a2a")

    def test_surface_state_to_task_status_mapping(self) -> None:
        """Verify the surface→task status mapping used by A2A."""
        from ido_client.protocols import _surface_state_to_task_status
        assert _surface_state_to_task_status("CREATED") == "TASK_STATE_INPUT_REQUIRED"
        assert _surface_state_to_task_status("INPUT_REQUIRED") == "TASK_STATE_INPUT_REQUIRED"
        assert _surface_state_to_task_status("COMPLETED") == "TASK_STATE_COMPLETED"
        assert _surface_state_to_task_status("REJECTED") == "TASK_STATE_REJECTED"
        assert _surface_state_to_task_status("CANCELLED") == "TASK_STATE_CANCELLED"
        assert _surface_state_to_task_status("EXPIRED") == "TASK_STATE_FAILED"
        assert _surface_state_to_task_status(None) == "TASK_STATE_INPUT_REQUIRED"
        assert _surface_state_to_task_status("UNKNOWN") == "UNKNOWN"
