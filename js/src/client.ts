/**
 * High-level Ido client — REST-based entry point.
 *
 * For MCP-based framework integrations, use the adapters in `adapters/`
 * instead. This client is for direct REST API usage.
 */

import { IdoConfig, configFromEnv, idoHeaders } from "./config.js";
import {
  IdoNotFoundError,
  IdoTimeoutError,
  raiseForStatus,
} from "./exceptions.js";
import {
  type CreateSurfaceRequest,
  type Surface,
  type Task,
  type TaskResult,
  toPayload,
} from "./models.js";

/** Map surface states to A2A-style task statuses. */
const SURFACE_TO_TASK_STATUS: Record<string, string> = {
  CREATED: "TASK_STATE_INPUT_REQUIRED",
  INPUT_REQUIRED: "TASK_STATE_INPUT_REQUIRED",
  COMPLETED: "TASK_STATE_COMPLETED",
  REJECTED: "TASK_STATE_REJECTED",
  CANCELLED: "TASK_STATE_CANCELLED",
  EXPIRED: "TASK_STATE_FAILED",
  DISMISSED: "TASK_STATE_COMPLETED",
  ARCHIVED: "TASK_STATE_CANCELLED",
};

export class IdoClient {
  readonly config: IdoConfig;
  private baseUrl: string;
  private headers: Record<string, string>;

  constructor(config?: IdoConfig) {
    this.config = config ?? configFromEnv();
    this.baseUrl = `${this.config.baseUrl}/api/v1`;
    this.headers = idoHeaders(this.config.apiKey);
  }

  /** Create a surface and return task/surface IDs. */
  async send(request: CreateSurfaceRequest): Promise<TaskResult> {
    const payload = toPayload(request as unknown as Record<string, unknown>);
    const resp = await fetch(`${this.baseUrl}/surfaces`, {
      method: "POST",
      headers: this.headers,
      body: JSON.stringify(payload),
    });
    await raiseForStatus(resp);
    return (await resp.json()) as TaskResult;
  }

  /** Convenience — send an approval surface. */
  async sendApproval(
    title: string,
    context: string,
    opts?: {
      userId?: string;
      callbackUrl?: string;
      callbackToken?: string;
      idempotencyKey?: string;
    },
  ): Promise<TaskResult> {
    return this.send({
      surface_type: "approval",
      surface_title: title,
      context,
      user_id: opts?.userId,
      idempotency_key: opts?.idempotencyKey,
      configuration: opts?.callbackUrl
        ? {
            pushNotificationConfig: {
              url: opts.callbackUrl,
              token: opts.callbackToken,
            },
          }
        : undefined,
    });
  }

  /** Convenience — send a form surface. */
  async sendForm(
    title: string,
    context: string,
    inputsSchema: Record<string, unknown>,
    opts?: {
      userId?: string;
      callbackUrl?: string;
      callbackToken?: string;
      idempotencyKey?: string;
    },
  ): Promise<TaskResult> {
    return this.send({
      surface_type: "form",
      surface_title: title,
      context,
      inputs_schema: inputsSchema,
      user_id: opts?.userId,
      idempotency_key: opts?.idempotencyKey,
      configuration: opts?.callbackUrl
        ? {
            pushNotificationConfig: {
              url: opts.callbackUrl,
              token: opts.callbackToken,
            },
          }
        : undefined,
    });
  }

  /** Poll a task by ID. */
  async getTask(taskId: string): Promise<Task> {
    const resp = await fetch(
      `${this.baseUrl}/surfaces?full=true`,
      { headers: this.headers },
    );
    await raiseForStatus(resp);
    const surfaces = (await resp.json()) as Array<Record<string, unknown>>;
    for (const s of surfaces) {
      if (s["task_id"] === taskId) {
        let artifacts: unknown = undefined;
        const rawData = s["data_json"];
        if (rawData) {
          if (typeof rawData === "string") {
            try {
              artifacts = JSON.parse(rawData);
            } catch {
              artifacts = undefined;
            }
          } else {
            artifacts = rawData;
          }
        }
        return {
          id: taskId,
          surface_id: s["surface_id"] as string | undefined,
          status:
            SURFACE_TO_TASK_STATUS[String(s["state"] ?? "")] ??
            "TASK_STATE_INPUT_REQUIRED",
          artifacts,
          surface: s as Record<string, unknown>,
        };
      }
    }
    throw new IdoNotFoundError(`Task ${taskId} not found`);
  }

  /** List all tasks for this API key. */
  async listTasks(): Promise<Task[]> {
    const resp = await fetch(
      `${this.baseUrl}/surfaces?full=true`,
      { headers: this.headers },
    );
    await raiseForStatus(resp);
    const surfaces = (await resp.json()) as Array<Record<string, unknown>>;
    return surfaces.map((s) => ({
      id: String(s["task_id"] ?? ""),
      surface_id: s["surface_id"] as string | undefined,
      status:
        SURFACE_TO_TASK_STATUS[String(s["state"] ?? "")] ??
        "TASK_STATE_INPUT_REQUIRED",
      surface: s as Record<string, unknown>,
    }));
  }

  /** Fetch full surface details. */
  async getSurface(surfaceId: string): Promise<Surface> {
    const resp = await fetch(
      `${this.baseUrl}/surfaces/${surfaceId}`,
      { headers: this.headers },
    );
    await raiseForStatus(resp);
    return (await resp.json()) as Surface;
  }

  /** Submit a response to a surface (agent-as-human). */
  async submitSurface(
    surfaceId: string,
    userInput: Record<string, unknown>,
    decision?: string,
  ): Promise<Record<string, unknown>> {
    const body: Record<string, unknown> = { user_input: userInput };
    if (decision) body["decision"] = decision;
    const resp = await fetch(
      `${this.baseUrl}/surfaces/${surfaceId}/submit`,
      {
        method: "POST",
        headers: this.headers,
        body: JSON.stringify(body),
      },
    );
    await raiseForStatus(resp);
    return (await resp.json()) as Record<string, unknown>;
  }

  /** Block until a task reaches a terminal state. */
  async waitForResult(
    taskId: string,
    opts?: { timeout?: number; pollInterval?: number },
  ): Promise<Task> {
    const timeout = opts?.timeout ?? 300_000;
    const interval = opts?.pollInterval ?? 2000;
    const deadline = Date.now() + timeout;

    while (Date.now() < deadline) {
      const task = await this.getTask(taskId);
      const terminal = [
        "TASK_STATE_COMPLETED",
        "TASK_STATE_REJECTED",
        "TASK_STATE_CANCELLED",
        "TASK_STATE_FAILED",
      ];
      if (task.status && terminal.includes(task.status)) {
        return task;
      }
      await new Promise((r) => setTimeout(r, interval));
    }
    throw new IdoTimeoutError(`Timeout waiting for task ${taskId}`);
  }
}
