/** Ido client library — AI-to-human interaction gateway client. */

export { IdoClient } from "./client.js";
export type { IdoConfig } from "./config.js";
export { IDO_API_KEY_HEADER, configFromEnv, idoHeaders } from "./config.js";
export {
  IdoAuthError,
  IdoConflictError,
  IdoError,
  IdoNotFoundError,
  IdoProtocolError,
  IdoTimeoutError,
  IdoValidationError,
  raiseForStatus,
} from "./exceptions.js";
export type {
  AgentCapabilities,
  AgentCard,
  AgentSkill,
  CallbackPayload,
  Configuration,
  CreateSurfaceRequest,
  PushNotificationConfig,
  Surface,
  SurfaceState as SurfaceStateType,
  SurfaceType as SurfaceTypeType,
  Task,
  TaskResult,
} from "./models.js";
export {
  Severity,
  SurfaceState,
  SurfaceType,
  TaskState,
  toPayload,
} from "./models.js";
export type { ToolDefinition, ToolSchema } from "./tools.js";
export {
  ANSWER_TASK_DESCRIPTION,
  ANSWER_TASK_SCHEMA,
  CHECK_TASK_DESCRIPTION,
  CHECK_TASK_SCHEMA,
  LIST_TASKS_DESCRIPTION,
  LIST_TASKS_SCHEMA,
  READ_TASK_DESCRIPTION,
  READ_TASK_SCHEMA,
  SEND_TASK_DESCRIPTION,
  SEND_TASK_SCHEMA,
  SKILLS_GUIDE_DESCRIPTION,
  SKILLS_GUIDE_SCHEMA,
  TOOL_DEFINITIONS,
} from "./tools.js";
