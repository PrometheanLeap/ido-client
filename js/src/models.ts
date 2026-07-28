/** Zod schemas mirroring the Ido surface and task models. */

import { z } from "zod";

// ── Enums ────────────────────────────────────────────────────

export const SurfaceType = z.enum(["form", "approval", "notification"]);
export type SurfaceType = z.infer<typeof SurfaceType>;

export const SurfaceState = z.enum([
  "CREATED",
  "INPUT_REQUIRED",
  "COMPLETED",
  "REJECTED",
  "CANCELLED",
  "EXPIRED",
  "DISMISSED",
  "ARCHIVED",
]);
export type SurfaceState = z.infer<typeof SurfaceState>;

export const TaskState = z.enum([
  "TASK_STATE_INPUT_REQUIRED",
  "TASK_STATE_COMPLETED",
  "TASK_STATE_REJECTED",
  "TASK_STATE_CANCELLED",
  "TASK_STATE_FAILED",
]);
export type TaskState = z.infer<typeof TaskState>;

export const Severity = z.enum(["info", "success", "warning", "error", "critical"]);
export type Severity = z.infer<typeof Severity>;

// ── Callback configuration ───────────────────────────────────

export const PushNotificationConfig = z.object({
  url: z.string(),
  token: z.string().optional(),
});
export type PushNotificationConfig = z.infer<typeof PushNotificationConfig>;

export const Configuration = z.object({
  pushNotificationConfig: PushNotificationConfig.optional(),
});
export type Configuration = z.infer<typeof Configuration>;

export const ActionValidation = z.object({
  approve: z.record(z.unknown()).optional(),
  reject: z.record(z.unknown()).optional(),
});
export type ActionValidation = z.infer<typeof ActionValidation>;

// ── Create surface request ───────────────────────────────────

export const CreateSurfaceRequest = z.object({
  surface_type: SurfaceType,
  surface_title: z.string().min(1).max(200),
  context: z.string().max(2000).optional(),
  user_id: z.string().max(320).optional(),
  severity: Severity.optional(),
  inputs_schema: z.record(z.unknown()).optional(),
  a2ui_layout: z.array(z.record(z.unknown())).optional(),
  initial_data_model: z.record(z.unknown()).optional(),
  expires_at: z.string().optional(),
  idempotency_key: z.string().max(128).optional(),
  configuration: Configuration.optional(),
  action_validation: ActionValidation.optional(),
});
export type CreateSurfaceRequest = z.infer<typeof CreateSurfaceRequest>;

// ── Surface & Task responses ─────────────────────────────────

export const Surface = z.object({
  surface_id: z.string(),
  tenant_id: z.string().optional(),
  task_id: z.string().optional(),
  type: z.string(),
  state: z.string(),
  title: z.string(),
  components_json: z.unknown().optional(),
  schema_json: z.unknown().optional(),
  data_json: z.unknown().optional(),
  context: z.string().optional(),
  user_id: z.string().optional(),
  severity: z.string().optional(),
  expires_at: z.string().optional(),
  viewed_at: z.string().optional(),
  created_at: z.string().optional(),
  updated_at: z.string().optional(),
});
export type Surface = z.infer<typeof Surface>;

export const Task = z.object({
  id: z.string(),
  surface_id: z.string().optional(),
  status: z.string().optional(),
  artifacts: z.unknown().optional(),
  reason: z.string().optional(),
  created_at: z.string().optional(),
  completed_at: z.string().optional(),
  surface: z.record(z.unknown()).optional(),
});
export type Task = z.infer<typeof Task>;

export const TaskResult = z.object({
  task_id: z.string(),
  surface_id: z.string(),
  task: z.record(z.unknown()).optional(),
  surface: z.record(z.unknown()).optional(),
});
export type TaskResult = z.infer<typeof TaskResult>;

// ── Callback payload ─────────────────────────────────────────

export const CallbackPayload = z.object({
  task_id: z.string(),
  surface_id: z.string(),
  status: z.string(), // "COMPLETED" | "REJECTED"
  user_input: z.record(z.unknown()).default({}),
  submitted_at: z.string().optional(),
});
export type CallbackPayload = z.infer<typeof CallbackPayload>;

// ── A2A Agent Card ───────────────────────────────────────────

export const AgentSkill = z.object({
  id: z.string(),
  name: z.string(),
  description: z.string().optional(),
  tags: z.array(z.string()).default([]),
  examples: z.array(z.string()).optional(),
  input_modes: z.array(z.string()).optional(),
  output_modes: z.array(z.string()).optional(),
});
export type AgentSkill = z.infer<typeof AgentSkill>;

export const AgentCapabilities = z.object({
  streaming: z.boolean().default(false),
  push_notifications: z.boolean().default(false),
  state_transition_history: z.boolean().default(false),
});
export type AgentCapabilities = z.infer<typeof AgentCapabilities>;

export const AgentCard = z.object({
  name: z.string(),
  description: z.string().optional(),
  url: z.string(),
  version: z.string().optional(),
  capabilities: AgentCapabilities.default({}),
  skills: z.array(AgentSkill).default([]),
});
export type AgentCard = z.infer<typeof AgentCard>;

// ── Helpers ──────────────────────────────────────────────────

/** Strip undefined values from an object (mimics Pydantic `exclude_none`). */
export function toPayload<T extends Record<string, unknown>>(
  data: T,
): Partial<T> {
  const result: Record<string, unknown> = {};
  for (const [key, value] of Object.entries(data)) {
    if (value !== undefined && value !== null) {
      result[key] = value;
    }
  }
  return result as Partial<T>;
}
