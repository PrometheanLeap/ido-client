/**
 * Framework-agnostic tool definitions for Ido.
 *
 * This module exposes all of Ido's MCP tools as JSON Schema definitions.
 * These are the same 6 tools the Ido MCP server exposes:
 *
 * - `ido_get_skills_guide` — fetch the full skills guide
 * - `ido_send_task` — create a surface (form/approval/notification)
 * - `ido_check_task` — poll a task's status
 * - `ido_list_tasks` — list all tasks
 * - `ido_read_task` — read full surface details
 * - `ido_answer_task` — submit a response (agent-as-human)
 */

// ── Tool schemas (JSON Schema — what the LLM sees) ──────────

export interface ToolSchema {
  type: "object";
  properties: Record<string, unknown>;
  required?: string[];
}

export interface ToolDefinition {
  name: string;
  description: string;
  inputSchema: ToolSchema;
}

export const SKILLS_GUIDE_SCHEMA: ToolSchema = {
  type: "object",
  properties: {},
};

export const SEND_TASK_SCHEMA: ToolSchema = {
  type: "object",
  properties: {
    surface_type: {
      type: "string",
      enum: ["form", "approval", "notification"],
      description:
        "form = human fills in fields; approval = yes/no; notification = fire-and-forget.",
    },
    surface_title: {
      type: "string",
      description: "Short title (max 200 chars).",
    },
    context: {
      type: "string",
      description: "Plain-text explanation of what you need.",
    },
    user_id: {
      type: "string",
      description: "Recipient email or ID. Required in corporate mode.",
    },
    severity: {
      type: "string",
      enum: ["info", "success", "warning", "error", "critical"],
      description: "Notifications only.",
    },
    inputs_schema: {
      type: "object",
      description:
        'JSON Schema for form fields. Example: {"properties": {"name": {"type": "string"}}, "required": ["name"]}.',
    },
    a2ui_layout: {
      type: "array",
      description: "A2UI component layout. Auto-generated if omitted.",
    },
    initial_data_model: {
      type: "object",
      description: "Pre-filled field values.",
    },
    expires_at: {
      type: "string",
      description: "ISO 8601 datetime. When the surface expires.",
    },
    idempotency_key: {
      type: "string",
      description: "Dedup key. Same key = same surface.",
    },
    configuration: {
      type: "object",
      description:
        'Callback config: {"pushNotificationConfig": {"url": "...", "token": "..."}}.',
    },
    action_validation: {
      type: "object",
      description: "Per-action validation for approvals.",
    },
  },
  required: ["surface_type", "surface_title"],
};

export const CHECK_TASK_SCHEMA: ToolSchema = {
  type: "object",
  properties: {
    task_id: { type: "string", description: "The task ID to check." },
  },
  required: ["task_id"],
};

export const LIST_TASKS_SCHEMA: ToolSchema = {
  type: "object",
  properties: {},
};

export const READ_TASK_SCHEMA: ToolSchema = {
  type: "object",
  properties: {
    task_id: { type: "string", description: "The task ID to read." },
  },
  required: ["task_id"],
};

export const ANSWER_TASK_SCHEMA: ToolSchema = {
  type: "object",
  properties: {
    task_id: { type: "string", description: "The task to answer." },
    user_input: {
      type: "object",
      description: "Field values to submit.",
    },
    decision: {
      type: "string",
      enum: ["approved", "rejected"],
      description: "For approvals.",
    },
  },
  required: ["task_id", "user_input"],
};

// ── Tool descriptions ────────────────────────────────────────

export const SKILLS_GUIDE_DESCRIPTION =
  "Get the Ido skills guide — the full component catalog, surface templates, " +
  "and validation rules. Call this BEFORE sending your first task to learn " +
  "how to construct surfaces correctly.";

export const SEND_TASK_DESCRIPTION =
  "Send a task to a human via Ido. Construct the payload — pick the " +
  "surface_type, write the title and context, define form fields if needed. " +
  "For approvals and forms, poll with ido_check_task afterwards. " +
  "For notifications, no wait is needed.";

export const CHECK_TASK_DESCRIPTION =
  "Poll a task's current status and result.";

export const LIST_TASKS_DESCRIPTION =
  "List all tasks for this API key.";

export const READ_TASK_DESCRIPTION =
  "Read full surface details including components and schema.";

export const ANSWER_TASK_DESCRIPTION =
  "Submit a response to a pending surface (agent-as-human pattern). " +
  "Use this when the agent itself is acting as the human responder.";

// ── Tool registry ────────────────────────────────────────────

/** All 6 Ido MCP tool definitions. */
export const TOOL_DEFINITIONS: ToolDefinition[] = [
  {
    name: "ido_get_skills_guide",
    description: SKILLS_GUIDE_DESCRIPTION,
    inputSchema: SKILLS_GUIDE_SCHEMA,
  },
  {
    name: "ido_send_task",
    description: SEND_TASK_DESCRIPTION,
    inputSchema: SEND_TASK_SCHEMA,
  },
  {
    name: "ido_check_task",
    description: CHECK_TASK_DESCRIPTION,
    inputSchema: CHECK_TASK_SCHEMA,
  },
  {
    name: "ido_list_tasks",
    description: LIST_TASKS_DESCRIPTION,
    inputSchema: LIST_TASKS_SCHEMA,
  },
  {
    name: "ido_read_task",
    description: READ_TASK_DESCRIPTION,
    inputSchema: READ_TASK_SCHEMA,
  },
  {
    name: "ido_answer_task",
    description: ANSWER_TASK_DESCRIPTION,
    inputSchema: ANSWER_TASK_SCHEMA,
  },
];
