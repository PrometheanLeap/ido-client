"""Ido client library — AI-to-human interaction gateway client.

Connect any AI agent to Ido to request human decisions (interrupts) and
receive typed, validated responses back (resume). Supports three protocols:
REST, A2A (JSON-RPC), and MCP (Model Context Protocol).
"""

from ido_client.callback import CallbackHandler, CallbackServer, QueuedHandler
from ido_client.client import IdoClient
from ido_client.config import IdoConfig, IDO_API_KEY_HEADER
from ido_client.exceptions import (
    IdoAuthError,
    IdoConflictError,
    IdoError,
    IdoNotFoundError,
    IdoTimeoutError,
    IdoValidationError,
)
from ido_client.models import (
    AgentCapabilities,
    AgentCard,
    AgentSkill,
    CallbackPayload,
    CreateSurfaceRequest,
    Severity,
    Surface,
    SurfaceState,
    SurfaceType,
    Task,
    TaskResult,
    TaskState,
)
from ido_client.protocols import (
    A2AProtocol,
    McpProtocol,
    RestProtocol,
)
from ido_client.resume import InterruptResume, ResumeOutcome
from ido_client.tools import (
    ANSWER_TASK_SCHEMA,
    CHECK_TASK_SCHEMA,
    LIST_TASKS_SCHEMA,
    READ_TASK_SCHEMA,
    SEND_TASK_SCHEMA,
    SKILLS_GUIDE_SCHEMA,
    WAIT_FOR_TASK_SCHEMA,
    IdoTool,
    IdoToolConfig,
)

__version__ = "0.1.0"

__all__ = [
    # Client
    "IdoClient",
    "IdoConfig",
    "IDO_API_KEY_HEADER",
    # Protocols
    "RestProtocol",
    "A2AProtocol",
    "McpProtocol",
    # Callback
    "CallbackServer",
    "CallbackHandler",
    "QueuedHandler",
    # Resume helper
    "InterruptResume",
    "ResumeOutcome",
    # Tools
    "IdoTool",
    "IdoToolConfig",
    "SKILLS_GUIDE_SCHEMA",
    "SEND_TASK_SCHEMA",
    "CHECK_TASK_SCHEMA",
    "LIST_TASKS_SCHEMA",
    "READ_TASK_SCHEMA",
    "ANSWER_TASK_SCHEMA",
    "WAIT_FOR_TASK_SCHEMA",
    # Models
    "Surface",
    "SurfaceType",
    "SurfaceState",
    "TaskState",
    "Severity",
    "Task",
    "TaskResult",
    "CreateSurfaceRequest",
    "CallbackPayload",
    # A2A Agent Card
    "AgentCard",
    "AgentSkill",
    "AgentCapabilities",
    # Exceptions
    "IdoError",
    "IdoAuthError",
    "IdoNotFoundError",
    "IdoTimeoutError",
    "IdoValidationError",
    "IdoConflictError",
]
