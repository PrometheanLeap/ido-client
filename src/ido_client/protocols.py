"""Protocol interface and implementations for talking to Ido.

Three protocols are supported — all share the same ``Protocol`` ABC so the
high-level :class:`~ido_client.client.IdoClient` can swap between them
without changing call sites.
"""

from __future__ import annotations

import abc
import json
import uuid
from typing import Any

import httpx

from ido_client.config import IdoConfig
from ido_client.exceptions import (
    IdoAuthError,
    IdoConflictError,
    IdoError,
    IdoNotFoundError,
    IdoProtocolError,
    IdoValidationError,
)
from ido_client.models import CreateSurfaceRequest, Surface, Task, TaskResult

# ── Shared HTTP helpers ──────────────────────────────────────


def _raise_for_status(resp: httpx.Response) -> None:
    """Translate HTTP error status codes into typed exceptions."""
    if resp.is_success:
        return
    try:
        body = resp.json()
        message = body.get("error") or body.get("message") or resp.text
        issues = body.get("issues")
    except Exception:
        message = resp.text
        issues = None

    if resp.status_code in (401, 403):
        raise IdoAuthError(message, status_code=resp.status_code)
    if resp.status_code == 404:
        raise IdoNotFoundError(message, status_code=resp.status_code)
    if resp.status_code == 409:
        raise IdoConflictError(message, status_code=resp.status_code)
    if resp.status_code in (400, 422):
        raise IdoValidationError(message, issues=issues)
    raise IdoError(message, status_code=resp.status_code)


# Surface states (from a2ui_surfaces.state) → A2A task statuses
_SURFACE_TO_TASK_STATUS = {
    "CREATED": "TASK_STATE_INPUT_REQUIRED",
    "INPUT_REQUIRED": "TASK_STATE_INPUT_REQUIRED",
    "COMPLETED": "TASK_STATE_COMPLETED",
    "REJECTED": "TASK_STATE_REJECTED",
    "CANCELLED": "TASK_STATE_CANCELLED",
    "EXPIRED": "TASK_STATE_FAILED",
    "DISMISSED": "TASK_STATE_COMPLETED",
    "ARCHIVED": "TASK_STATE_CANCELLED",
}


def _surface_state_to_task_status(surface_state: str | None) -> str:
    """Map a surface state to the corresponding A2A task status."""
    if not surface_state:
        return "TASK_STATE_INPUT_REQUIRED"
    return _SURFACE_TO_TASK_STATUS.get(surface_state, surface_state)


# ── Protocol ABC ─────────────────────────────────────────────


class Protocol(abc.ABC):
    """Abstract protocol interface."""

    def __init__(self, config: IdoConfig) -> None:
        self.config = config

    @abc.abstractmethod
    async def send_surface(self, request: CreateSurfaceRequest) -> TaskResult:
        """Create a surface and return the task/surface IDs."""

    @abc.abstractmethod
    async def get_task(self, task_id: str) -> Task:
        """Poll a task by ID."""

    @abc.abstractmethod
    async def list_tasks(self) -> list[Task]:
        """List all tasks for this API key."""

    @abc.abstractmethod
    async def cancel_task(self, task_id: str) -> dict[str, Any]:
        """Cancel a task."""

    @abc.abstractmethod
    async def get_surface(self, surface_id: str) -> Surface:
        """Fetch full surface details."""

    @abc.abstractmethod
    async def submit_surface(
        self,
        surface_id: str,
        user_input: dict[str, Any] | None = None,
        decision: str | None = None,
    ) -> dict[str, Any]:
        """Submit a response to a surface (agent-as-human pattern)."""

    async def close(self) -> None:  # noqa: B027
        """Release any underlying resources."""


# ── REST ─────────────────────────────────────────────────────


class RestProtocol(Protocol):
    """REST protocol — ``POST /api/v1/surfaces``, ``GET /api/v1/surfaces/:id``, etc."""

    def __init__(self, config: IdoConfig) -> None:
        super().__init__(config)
        self._client = httpx.AsyncClient(
            base_url=config.api_v1,
            headers=config.headers(),
            timeout=config.timeout,
        )

    async def send_surface(self, request: CreateSurfaceRequest) -> TaskResult:
        resp = await self._client.post("/surfaces", json=request.to_payload())
        _raise_for_status(resp)
        data = resp.json()
        return TaskResult(
            task_id=data["task_id"],
            surface_id=data["surface_id"],
            task=data.get("task"),
            surface=data.get("surface"),
        )

    async def get_task(self, task_id: str) -> Task:
        # REST doesn't have a dedicated task endpoint — fetch surfaces and
        # match by task_id. Map the surface state to the A2A task status.
        # The human's submitted input is in data_json on the surface.
        resp = await self._client.get("/surfaces", params={"full": "true"})
        _raise_for_status(resp)
        surfaces = resp.json()
        for s in surfaces:
            if s.get("task_id") == task_id:
                # Parse the human's submitted input from data_json
                artifacts: Any = None
                raw_data = s.get("data_json")
                if raw_data:
                    if isinstance(raw_data, str):
                        try:
                            artifacts = json.loads(raw_data)
                        except (json.JSONDecodeError, TypeError):
                            artifacts = None
                    elif isinstance(raw_data, dict):
                        artifacts = raw_data
                return Task(
                    id=task_id,
                    surface_id=s["surface_id"],
                    status=_surface_state_to_task_status(s.get("state")),
                    artifacts=artifacts,
                    surface=s,
                )
        raise IdoNotFoundError(f"Task {task_id} not found")

    async def list_tasks(self) -> list[Task]:
        resp = await self._client.get("/surfaces", params={"full": "true"})
        _raise_for_status(resp)
        surfaces = resp.json()
        return [
            Task(
                id=s.get("task_id", ""),
                surface_id=s["surface_id"],
                status=_surface_state_to_task_status(s.get("state")),
                surface=s,
            )
            for s in surfaces
        ]

    async def cancel_task(self, task_id: str) -> dict[str, Any]:
        # Find the surface_id for this task, then decline
        task = await self.get_task(task_id)
        if not task.surface_id:
            raise IdoNotFoundError(f"Surface for task {task_id} not found")
        resp = await self._client.post(f"/surfaces/{task.surface_id}/decline")
        _raise_for_status(resp)
        return resp.json()

    async def get_surface(self, surface_id: str) -> Surface:
        resp = await self._client.get(f"/surfaces/{surface_id}")
        _raise_for_status(resp)
        return Surface.model_validate(resp.json())

    async def submit_surface(
        self,
        surface_id: str,
        user_input: dict[str, Any] | None = None,
        decision: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"user_input": user_input or {}}
        if decision:
            body["decision"] = decision
        resp = await self._client.post(f"/surfaces/{surface_id}/submit", json=body)
        _raise_for_status(resp)
        return resp.json()

    async def close(self) -> None:
        await self._client.aclose()


# ── A2A (JSON-RPC) ───────────────────────────────────────────


class A2AProtocol(Protocol):
    """A2A protocol — JSON-RPC 2.0 over ``POST /api/v1/a2a``."""

    def __init__(self, config: IdoConfig) -> None:
        super().__init__(config)
        self._client = httpx.AsyncClient(
            base_url=config.base_url,
            headers=config.headers(),
            timeout=config.timeout,
        )
        self._endpoint = f"{config.api_v1}/a2a"

    async def _rpc(self, method: str, params: dict[str, Any] | None = None) -> Any:
        request = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params or {},
            "id": str(uuid.uuid4()),
        }
        resp = await self._client.post(self._endpoint, json=request)
        _raise_for_status(resp)
        data = resp.json()
        if "error" in data:
            err = data["error"]
            code = err.get("code", -1)
            msg = err.get("message", "Unknown error")
            if code == -32601:
                raise IdoNotFoundError(msg)
            if code in (-32602, -32603):
                raise IdoValidationError(msg)
            raise IdoProtocolError(f"[{code}] {msg}")
        return data.get("result")

    async def send_surface(self, request: CreateSurfaceRequest) -> TaskResult:
        result = await self._rpc("message/send", request.to_payload())
        task = result.get("task", {})
        return TaskResult(
            task_id=task.get("id", ""),
            surface_id=task.get("surface_id", ""),
            task=task,
        )

    async def get_task(self, task_id: str) -> Task:
        result = await self._rpc("tasks/get", {"task_id": task_id})
        return Task.model_validate(result)

    async def list_tasks(self) -> list[Task]:
        result = await self._rpc("tasks/list")
        return [Task.model_validate(t) for t in result]

    async def cancel_task(self, task_id: str) -> dict[str, Any]:
        result = await self._rpc("tasks/cancel", {"task_id": task_id})
        return result if isinstance(result, dict) else {"result": result}

    async def get_surface(self, surface_id: str) -> Surface:
        # A2A doesn't have a direct surface endpoint — use the REST path
        resp = await self._client.get(f"{self.config.api_v1}/surfaces/{surface_id}")
        _raise_for_status(resp)
        return Surface.model_validate(resp.json())

    async def submit_surface(
        self,
        surface_id: str,
        user_input: dict[str, Any] | None = None,
        decision: str | None = None,
    ) -> dict[str, Any]:
        resp = await self._client.post(
            f"{self.config.api_v1}/surfaces/{surface_id}/submit",
            json={"user_input": user_input or {}, "decision": decision},
        )
        _raise_for_status(resp)
        return resp.json()

    async def close(self) -> None:
        await self._client.aclose()


# ── MCP (Model Context Protocol) ─────────────────────────────


class McpProtocol(Protocol):
    """MCP protocol — JSON-RPC 2.0 over ``POST /api/v1/mcp`` with tool calls."""

    def __init__(self, config: IdoConfig) -> None:
        super().__init__(config)
        self._client = httpx.AsyncClient(
            base_url=config.base_url,
            headers=config.headers(),
            timeout=config.timeout,
        )
        self._endpoint = f"{self.config.api_v1}/mcp"
        self._initialized = False

    async def _ensure_initialized(self) -> None:
        if self._initialized:
            return
        await self._rpc("initialize")
        self._initialized = True

    async def _rpc(self, method: str, params: dict[str, Any] | None = None) -> Any:
        request = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params or {},
            "id": str(uuid.uuid4()),
        }
        resp = await self._client.post(self._endpoint, json=request)
        _raise_for_status(resp)
        data = resp.json()
        if "error" in data:
            err = data["error"]
            raise IdoProtocolError(f"[{err.get('code')}] {err.get('message')}")
        return data.get("result")

    async def _call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        await self._ensure_initialized()
        result = await self._rpc("tools/call", {"name": name, "arguments": arguments})
        # MCP wraps results in content blocks
        if isinstance(result, dict) and "content" in result:
            content = result["content"]
            if isinstance(content, list) and content:
                text = content[0].get("text", "")
                try:
                    return json.loads(text)
                except (json.JSONDecodeError, TypeError):
                    return text
        return result

    async def send_surface(self, request: CreateSurfaceRequest) -> TaskResult:
        payload = request.to_payload()
        result = await self._call_tool("ido_send_task", payload)
        if isinstance(result, dict):
            task = result.get("task", result)
            return TaskResult(
                task_id=task.get("id", task.get("task_id", "")),
                surface_id=task.get("surface_id", ""),
                task=task,
            )
        raise IdoProtocolError(f"Unexpected MCP response: {result}")

    async def get_task(self, task_id: str) -> Task:
        result = await self._call_tool("ido_check_task", {"task_id": task_id})
        if isinstance(result, dict):
            return Task.model_validate(result)
        raise IdoProtocolError(f"Unexpected MCP response: {result}")

    async def list_tasks(self) -> list[Task]:
        result = await self._call_tool("ido_list_tasks", {})
        if isinstance(result, list):
            return [Task.model_validate(t) for t in result]
        return []

    async def cancel_task(self, task_id: str) -> dict[str, Any]:
        # MCP doesn't expose cancel directly — use A2A or REST
        resp = await self._client.post(
            f"{self.config.api_v1}/surfaces/decline",
            json={"task_id": task_id},
        )
        _raise_for_status(resp)
        return resp.json()

    async def get_surface(self, surface_id: str) -> Surface:
        result = await self._call_tool("ido_read_task", {"surface_id": surface_id})
        if isinstance(result, dict) and "surface" in result:
            return Surface.model_validate(result["surface"])
        if isinstance(result, dict):
            return Surface.model_validate(result)
        raise IdoProtocolError(f"Unexpected MCP response: {result}")

    async def submit_surface(
        self,
        surface_id: str,
        user_input: dict[str, Any] | None = None,
        decision: str | None = None,
    ) -> dict[str, Any]:
        result = await self._call_tool(
            "ido_answer_task",
            {"surface_id": surface_id, "user_input": user_input or {}, "decision": decision},
        )
        return result if isinstance(result, dict) else {"result": result}

    async def close(self) -> None:
        await self._client.aclose()


# ── Factory ──────────────────────────────────────────────────


def create_protocol(config: IdoConfig) -> Protocol:
    """Create the appropriate protocol implementation based on config."""
    proto = config.protocol.lower()
    if proto == "rest":
        return RestProtocol(config)
    if proto == "a2a":
        return A2AProtocol(config)
    if proto == "mcp":
        return McpProtocol(config)
    raise IdoError(f"Unknown protocol: {config.protocol}")
