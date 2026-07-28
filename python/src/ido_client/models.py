"""Pydantic models mirroring the Ido surface and task schemas."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

# ── Enums ────────────────────────────────────────────────────


class SurfaceType(str, Enum):
    FORM = "form"
    APPROVAL = "approval"
    NOTIFICATION = "notification"


class SurfaceState(str, Enum):
    CREATED = "CREATED"
    INPUT_REQUIRED = "INPUT_REQUIRED"
    COMPLETED = "COMPLETED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"
    DISMISSED = "DISMISSED"
    ARCHIVED = "ARCHIVED"


class TaskState(str, Enum):
    INPUT_REQUIRED = "TASK_STATE_INPUT_REQUIRED"
    COMPLETED = "TASK_STATE_COMPLETED"
    REJECTED = "TASK_STATE_REJECTED"
    CANCELLED = "TASK_STATE_CANCELLED"
    FAILED = "TASK_STATE_FAILED"


class Severity(str, Enum):
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


# ── Callback configuration ───────────────────────────────────


class PushNotificationConfig(BaseModel):
    """Webhook callback configuration sent with a surface."""

    url: str
    token: str | None = None


class Configuration(BaseModel):
    """Optional configuration block on a surface request."""

    push_notification_config: PushNotificationConfig | None = Field(
        default=None, alias="pushNotificationConfig"
    )

    model_config = {"populate_by_name": True}


class ActionValidation(BaseModel):
    """Per-action validation rules for approval surfaces."""

    approve: dict[str, Any] | None = None
    reject: dict[str, Any] | None = None


# ── Create surface request ───────────────────────────────────


class CreateSurfaceRequest(BaseModel):
    """Canonical payload for creating a surface across all protocols.

    Mirrors the Ido `MessageSendSchema`. Any field set to ``None`` is omitted
    from the serialized payload.
    """

    surface_type: SurfaceType
    surface_title: str = Field(..., min_length=1, max_length=200)
    context: str | None = Field(default=None, max_length=2000)
    user_id: str | None = Field(default=None, max_length=320)
    severity: Severity | None = None
    inputs_schema: dict[str, Any] | None = None
    a2ui_layout: list[dict[str, Any]] | None = None
    initial_data_model: dict[str, Any] | None = None
    expires_at: str | None = None
    idempotency_key: str | None = Field(default=None, max_length=128)
    configuration: Configuration | None = None
    action_validation: ActionValidation | None = None

    def to_payload(self) -> dict[str, Any]:
        """Serialize to the wire format expected by Ido, dropping ``None`` values."""
        data = self.model_dump(by_alias=True, exclude_none=True, mode="json")
        return data


# ── Surface & Task responses ─────────────────────────────────


class Surface(BaseModel):
    """A surface as returned by Ido."""

    surface_id: str
    tenant_id: str | None = None
    task_id: str | None = None
    type: str
    state: str
    title: str
    components_json: Any = None
    surface_schema_json: Any = Field(default=None, alias="schema_json")
    data_json: Any = None
    context: str | None = None
    user_id: str | None = None
    severity: str | None = None
    expires_at: str | None = None
    viewed_at: str | None = None
    created_at: str | None = None
    updated_at: str | None = None

    model_config = {"populate_by_name": True}


class Task(BaseModel):
    """An A2A task as returned by Ido."""

    task_id: str = Field(alias="id")
    surface_id: str | None = None
    status: str | None = None
    artifacts: Any = None
    reason: str | None = None
    created_at: str | None = None
    completed_at: str | None = None
    surface: dict[str, Any] | None = None

    model_config = {"populate_by_name": True}


class TaskResult(BaseModel):
    """Result returned when creating a surface."""

    task_id: str
    surface_id: str
    task: dict[str, Any] | None = None
    surface: dict[str, Any] | None = None


# ── Callback payload ─────────────────────────────────────────


class CallbackPayload(BaseModel):
    """The webhook payload Ido POSTs to your callback URL when a human responds."""

    task_id: str
    surface_id: str
    status: str  # "COMPLETED" | "REJECTED"
    user_input: dict[str, Any] = Field(default_factory=dict)
    submitted_at: str | None = None

    @property
    def is_approved(self) -> bool:
        return self.status.upper() == "COMPLETED"

    @property
    def is_rejected(self) -> bool:
        return self.status.upper() == "REJECTED"


# ── A2A Agent Card (discovery) ───────────────────────────────


class AgentSkill(BaseModel):
    """A capability exposed by an A2A agent."""

    id: str
    name: str
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    examples: list[str] | None = None
    input_modes: list[str] | None = None
    output_modes: list[str] | None = None


class AgentCapabilities(BaseModel):
    """What an A2A agent can do."""

    streaming: bool = False
    push_notifications: bool = False
    state_transition_history: bool = False


class AgentCard(BaseModel):
    """A2A agent card — the discovery document at /.well-known/agent-card.json.

    Frameworks that support A2A natively (ADK, AutoGen) use agent cards for
    zero-configuration discovery. The card tells clients:
    - Where to send requests (``url``)
    - What the agent can do (``skills``)
    - How to authenticate (``auth_schemes``, if any)
    """

    name: str
    description: str
    url: str  # The A2A JSON-RPC endpoint
    version: str = "1.0.0"
    provider: dict[str, Any] | None = None
    capabilities: AgentCapabilities = Field(default_factory=AgentCapabilities)
    skills: list[AgentSkill] = Field(default_factory=list)
    auth_schemes: list[dict[str, Any]] | None = None
    default_input_modes: list[str] = Field(default_factory=lambda: ["text"])
    default_output_modes: list[str] = Field(default_factory=lambda: ["text"])
    documentation_url: str | None = None
    icon_url: str | None = None
