/** Exception hierarchy for the Ido client. */

export class IdoError extends Error {
  statusCode?: number;

  constructor(message: string, statusCode?: number) {
    super(message);
    this.name = "IdoError";
    this.statusCode = statusCode;
  }
}

export class IdoAuthError extends IdoError {
  constructor(message: string, statusCode?: number) {
    super(message, statusCode);
    this.name = "IdoAuthError";
  }
}

export class IdoNotFoundError extends IdoError {
  constructor(message: string, statusCode?: number) {
    super(message, statusCode);
    this.name = "IdoNotFoundError";
  }
}

export class IdoValidationError extends IdoError {
  issues: string[];

  constructor(message: string, issues?: string[]) {
    super(message);
    this.name = "IdoValidationError";
    this.issues = issues ?? [];
  }
}

export class IdoConflictError extends IdoError {
  constructor(message: string, statusCode?: number) {
    super(message, statusCode);
    this.name = "IdoConflictError";
  }
}

export class IdoTimeoutError extends IdoError {
  constructor(message: string) {
    super(message);
    this.name = "IdoTimeoutError";
  }
}

export class IdoProtocolError extends IdoError {
  constructor(message: string) {
    super(message);
    this.name = "IdoProtocolError";
  }
}

/** Translate HTTP error status codes into typed exceptions. */
export async function raiseForStatus(response: Response): Promise<void> {
  if (response.ok) return;

  let message: string;
  let issues: string[] | undefined;
  try {
    const body = await response.json() as Record<string, unknown>;
    message = String(body["error"] ?? body["message"] ?? response.statusText);
    issues = Array.isArray(body["issues"]) ? body["issues"] as string[] : undefined;
  } catch {
    message = response.statusText;
  }

  const status = response.status;
  if (status === 401 || status === 403) throw new IdoAuthError(message, status);
  if (status === 404) throw new IdoNotFoundError(message, status);
  if (status === 409) throw new IdoConflictError(message, status);
  if (status === 400 || status === 422) throw new IdoValidationError(message, issues);
  throw new IdoError(message, status);
}
