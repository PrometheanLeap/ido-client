"""Framework-agnostic tool definitions for Ido.

This module exposes **all of Ido's MCP tools** as framework-agnostic
callables. The LLM sees the same tool surface as Ido's MCP server:

- ``ido_get_skills_guide`` — fetch the full skills guide (component catalog,
  templates, validation rules). The LLM should call this before sending its
  first task.
- ``ido_send_task`` — create a surface (form/approval/notification). The LLM
  constructs the entire payload.
- ``ido_check_task`` — poll a task's status.
- ``ido_list_tasks`` — list all tasks.
- ``ido_read_task`` — read full surface details.
- ``ido_answer_task`` — submit a response to a pending surface.

Plus one convenience tool for the interrupt/resume pattern:

- ``ido_wait_for_task`` — blocks until a task reaches a terminal state
  (polling or callback). Saves the LLM from calling ``ido_check_task``
  in a loop.

All errors are returned as structured responses (``{"error": "..."}``) so
the LLM can retry — exceptions are never raised to the agent framework.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ido_client.callback import CallbackServer
from ido_client.client import IdoClient
from ido_client.exceptions import IdoError, IdoTimeoutError
from ido_client.models import CreateSurfaceRequest
from ido_client.resume import InterruptResume

# ── Tool schemas (what the LLM sees) ─────────────────────────


SKILLS_GUIDE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {},
    "description": "No arguments. Returns the full Ido skills guide.",
}

SEND_TASK_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "surface_type": {
            "type": "string",
            "enum": ["form", "approval", "notification"],
            "description": "form = human fills in fields; approval = yes/no; notification = fire-and-forget.",
        },
        "surface_title": {"type": "string", "description": "Short title (max 200 chars)."},
        "context": {"type": "string", "description": "Plain-text explanation of what you need."},
        "user_id": {"type": "string", "description": "Recipient email or ID. Required in corporate mode."},
        "severity": {
            "type": "string",
            "enum": ["info", "success", "warning", "error", "critical"],
            "description": "Notifications only.",
        },
        "inputs_schema": {
            "type": "object",
            "description": "JSON Schema for form fields. Example: {\"properties\": {\"name\": {\"type\": \"string\"}}, \"required\": [\"name\"]}.",
        },
        "a2ui_layout": {"type": "array", "description": "A2UI component layout. Auto-generated if omitted."},
        "initial_data_model": {"type": "object", "description": "Pre-filled field values."},
        "expires_at": {"type": "string", "description": "ISO 8601 datetime. When the surface expires."},
        "idempotency_key": {"type": "string", "description": "Dedup key. Same key = same surface."},
        "configuration": {
            "type": "object",
            "description": "Callback config: {\"pushNotificationConfig\": {\"url\": \"...\", \"token\": \"...\"}}.",
        },
        "action_validation": {"type": "object", "description": "Per-action validation for approvals."},
    },
    "required": ["surface_type", "surface_title"],
}

CHECK_TASK_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"task_id": {"type": "string", "description": "The task ID to check."}},
    "required": ["task_id"],
}

LIST_TASKS_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {},
}

READ_TASK_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"task_id": {"type": "string", "description": "The task ID to read."}},
    "required": ["task_id"],
}

ANSWER_TASK_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "task_id": {"type": "string", "description": "The task to answer."},
        "user_input": {"type": "object", "description": "Field values to submit."},
        "decision": {"type": "string", "enum": ["approved", "rejected"], "description": "For approvals."},
    },
    "required": ["task_id", "user_input"],
}

WAIT_FOR_TASK_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "task_id": {"type": "string", "description": "The task ID to wait for."},
        "timeout": {"type": "number", "description": "Max seconds to wait (default 300)."},
    },
    "required": ["task_id"],
}


# ── Tool descriptions ────────────────────────────────────────


SKILLS_GUIDE_DESCRIPTION = (
    "Get the Ido skills guide — the full component catalog, surface templates, "
    "and validation rules. Call this BEFORE sending your first task to learn "
    "how to construct surfaces correctly."
)

SEND_TASK_DESCRIPTION = (
    "Send a task to a human via Ido. You construct the payload — pick the "
    "surface_type, write the title and context, define form fields if needed. "
    "For approvals and forms, use ido_wait_for_task afterwards to get the "
    "human's response. For notifications, no wait is needed."
)

CHECK_TASK_DESCRIPTION = "Poll a task's current status and result."

LIST_TASKS_DESCRIPTION = "List all tasks for this API key."

READ_TASK_DESCRIPTION = "Read full surface details including components and schema."

ANSWER_TASK_DESCRIPTION = (
    "Submit a response to a pending surface (agent-as-human pattern). "
    "Use this when the agent itself is acting as the human responder."
)

WAIT_FOR_TASK_DESCRIPTION = (
    "Block until a task reaches a terminal state (completed, rejected, "
    "cancelled, or expired). Returns the final status and the human's "
    "response. Use this after ido_send_task for approvals and forms."
)

SEND_AND_PARK_SCHEMA: dict[str, Any] = SEND_TASK_SCHEMA  # same shape as send_task

SEND_AND_PARK_DESCRIPTION = (
    "Send a task to a human via Ido and return immediately — do NOT wait. "
    "The agent will be parked (state saved) and resumed later when the "
    "human responds. Use this instead of ido_send_task + ido_wait_for_task "
    "when the agent should not stay alive while waiting."
)


# ── Config ───────────────────────────────────────────────────


@dataclass
class IdoToolConfig:
    """Configuration for IdoTool construction.

    Parameters
    ----------
    client:
        The :class:`~ido_client.IdoClient` to send surfaces through.
    resume:
        How to wait for responses: ``"poll"`` (default) or ``"callback"``.
    callback_server:
        Required if ``resume="callback"``.
    poll_interval:
        Seconds between status polls (polling mode only).
    timeout:
        Default seconds to wait for a human response.
    """

    client: IdoClient
    resume: str = "poll"
    callback_server: CallbackServer | None = None
    poll_interval: float = 2.0
    timeout: float = 300.0

    def __post_init__(self) -> None:
        if self.resume == "callback" and self.callback_server is None:
            raise ValueError("callback_server is required when resume='callback'")

    @property
    def interrupt_resume(self) -> InterruptResume:
        return InterruptResume(
            self.client,
            callback_server=self.callback_server,
            poll_interval=self.poll_interval,
        )


# ── IdoTool ─────────────────────────────────────────────────


class IdoTool:
    """Exposes all Ido MCP tools as framework-agnostic callables.

    The LLM sees the same tools as Ido's MCP server. All errors are
    returned as ``{"error": "..."}`` so the LLM can retry — no exceptions
    are raised to the agent framework.
    """

    def __init__(self, config: IdoToolConfig) -> None:
        self.config = config

    # ── ido_get_skills_guide ────────────────────────────────

    async def ido_get_skills_guide(self) -> dict[str, Any]:
        """Fetch the Ido skills guide."""
        try:
            resp = await self.config.client.protocol._client.get(
                f"{self.config.client.config.api_v1}/skills-guide"
            )
            if resp.is_success:
                return resp.json()
            return {"error": f"HTTP {resp.status_code}: {resp.text}"}
        except Exception as exc:
            return {"error": str(exc)}

    # ── ido_send_task ────────────────────────────────────────

    async def ido_send_task(self, **kwargs: Any) -> dict[str, Any]:
        """Create a surface. The LLM constructs the full payload."""
        try:
            request = CreateSurfaceRequest(**kwargs)
            result = await self.config.client.send(request)
            if kwargs.get("surface_type") != "notification":
                return {
                    "task_id": result.task_id,
                    "surface_id": result.surface_id,
                    "message": (
                        f"Surface created. Call ido_wait_for_task with "
                        f"task_id='{result.task_id}' to get the human's response."
                    ),
                }
            return {
                "task_id": result.task_id,
                "surface_id": result.surface_id,
                "message": "Notification sent.",
            }
        except IdoError as exc:
            return {"error": str(exc), "retry": True}
        except Exception as exc:
            return {"error": str(exc), "retry": True}

    # ── ido_check_task ───────────────────────────────────────

    async def ido_check_task(self, *, task_id: str) -> dict[str, Any]:
        """Poll a task's current status."""
        try:
            task = await self.config.client.get_task(task_id)
            return {
                "task_id": task.task_id,
                "surface_id": task.surface_id,
                "status": task.status,
                "artifacts": task.artifacts,
                "reason": task.reason,
            }
        except IdoError as exc:
            return {"error": str(exc)}
        except Exception as exc:
            return {"error": str(exc)}

    # ── ido_list_tasks ───────────────────────────────────────

    async def ido_list_tasks(self) -> dict[str, Any]:
        """List all tasks for this API key."""
        try:
            tasks = await self.config.client.list_tasks()
            return {
                "tasks": [
                    {
                        "task_id": t.task_id,
                        "surface_id": t.surface_id,
                        "status": t.status,
                    }
                    for t in tasks
                ]
            }
        except IdoError as exc:
            return {"error": str(exc)}
        except Exception as exc:
            return {"error": str(exc)}

    # ── ido_read_task ───────────────────────────────────────

    async def ido_read_task(self, *, task_id: str) -> dict[str, Any]:
        """Read full surface details including components and schema."""
        try:
            task = await self.config.client.get_task(task_id)
            if task.surface_id:
                surface = await self.config.client.get_surface(task.surface_id)
                return {
                    "task_id": task.task_id,
                    "status": task.status,
                    "surface": surface.model_dump(by_alias=True, exclude_none=True),
                }
            return {"task_id": task.task_id, "status": task.status}
        except IdoError as exc:
            return {"error": str(exc)}
        except Exception as exc:
            return {"error": str(exc)}

    # ── ido_answer_task ──────────────────────────────────────

    async def ido_answer_task(
        self,
        *,
        task_id: str,
        user_input: dict[str, Any],
        decision: str | None = None,
    ) -> dict[str, Any]:
        """Submit a response to a pending surface (agent-as-human pattern)."""
        try:
            task = await self.config.client.get_task(task_id)
            if not task.surface_id:
                return {"error": f"Task {task_id} has no surface"}
            result = await self.config.client.submit_surface(
                task.surface_id, user_input=user_input, decision=decision
            )
            return {"submitted": True, "result": result}
        except IdoError as exc:
            return {"error": str(exc)}
        except Exception as exc:
            return {"error": str(exc)}

    # ── ido_wait_for_task (convenience) ─────────────────────

    async def ido_wait_for_task(
        self,
        *,
        task_id: str,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Block until a task reaches a terminal state."""
        actual_timeout = timeout or self.config.timeout
        try:
            task = await self.config.client.wait_for_result(
                task_id, timeout=actual_timeout
            )
            user_input: dict[str, Any] = {}
            if task.artifacts and isinstance(task.artifacts, dict):
                # A2A returns {"user_input": {...}} or the raw fields directly.
                # REST returns the raw submitted fields from data_json.
                if "user_input" in task.artifacts:
                    user_input = task.artifacts["user_input"]
                else:
                    user_input = task.artifacts
            status = task.status or "UNKNOWN"
            decision = (
                "approved" if status == "TASK_STATE_COMPLETED"
                else "rejected" if status == "TASK_STATE_REJECTED"
                else "cancelled" if status == "TASK_STATE_CANCELLED"
                else "expired" if status == "TASK_STATE_FAILED"
                else "unknown"
            )
            return {
                "task_id": task.task_id,
                "surface_id": task.surface_id,
                "status": status,
                "decision": decision,
                "user_input": user_input,
            }
        except IdoTimeoutError as exc:
            return {"error": str(exc), "task_id": task_id, "timed_out": True}
        except IdoError as exc:
            return {"error": str(exc), "task_id": task_id}
        except Exception as exc:
            return {"error": str(exc), "task_id": task_id}

    # ── ido_send_and_park (for park/resume modes) ───────────

    async def ido_send_and_park(self, **kwargs: Any) -> dict[str, Any]:
        """Create a surface and return immediately — do NOT block.

        For park/resume modes: the agent saves its state, dies, and is
        resumed later by an external trigger (poll or callback).
        """
        try:
            request = CreateSurfaceRequest(**kwargs)
            result = await self.config.client.send(request)
            return {
                "task_id": result.task_id,
                "surface_id": result.surface_id,
                "parked": True,
                "message": (
                    f"Surface created. The agent is now parked. "
                    f"Resume with task_id='{result.task_id}' after the "
                    f"human responds."
                ),
            }
        except IdoError as exc:
            return {"error": str(exc), "retry": True}
        except Exception as exc:
            return {"error": str(exc), "retry": True}

    # ── Tool registry (used by adapters) ────────────────────
    # These 6 tools mirror the Ido MCP server's tool list exactly.
    # ido_wait_for_task and ido_send_and_park are Python-only conveniences
    # (not exposed by the MCP server) and are excluded here.

    TOOLS: list[tuple[str, str, dict[str, Any]]] = [
        ("ido_get_skills_guide", SKILLS_GUIDE_DESCRIPTION, SKILLS_GUIDE_SCHEMA),
        ("ido_send_task", SEND_TASK_DESCRIPTION, SEND_TASK_SCHEMA),
        ("ido_check_task", CHECK_TASK_DESCRIPTION, CHECK_TASK_SCHEMA),
        ("ido_list_tasks", LIST_TASKS_DESCRIPTION, LIST_TASKS_SCHEMA),
        ("ido_read_task", READ_TASK_DESCRIPTION, READ_TASK_SCHEMA),
        ("ido_answer_task", ANSWER_TASK_DESCRIPTION, ANSWER_TASK_SCHEMA),
    ]
