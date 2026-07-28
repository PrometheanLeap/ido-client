/** Configuration for the Ido client. */

/** The HTTP header name used to authenticate with the Ido server. */
export const IDO_API_KEY_HEADER = "X-Ido-Api-Key";

/** Connection configuration for an Ido server. */
export interface IdoConfig {
  /** Root URL of the Ido proxy, e.g. `http://localhost:8645`. */
  baseUrl: string;
  /** API key (`ido_k_...`). Required for all non-dev modes. */
  apiKey?: string;
  /** Which protocol to use: `"rest"`, `"a2a"`, or `"mcp"`. Default: `"rest"`. */
  protocol?: string;
  /** HTTP request timeout in milliseconds. Default: 30_000. */
  timeout?: number;
}

/** Build a config from environment variables. */
export function configFromEnv(): IdoConfig {
  return {
    baseUrl: (process.env["IDO_BASE_URL"] ?? "http://localhost:8645").replace(/\/+$/, ""),
    apiKey: process.env["IDO_API_KEY"],
    protocol: process.env["IDO_PROTOCOL"] ?? "rest",
    timeout: Number(process.env["IDO_TIMEOUT"] ?? "30000"),
  };
}

/** Return headers for Ido API requests. */
export function idoHeaders(apiKey?: string): Record<string, string> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (apiKey) {
    headers[IDO_API_KEY_HEADER] = apiKey;
  }
  return headers;
}
