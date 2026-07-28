/**
 * Shared setup for Raw MCP adapter examples.
 *
 * Used by both park and resume scripts to ensure identical agent configuration.
 */

import { createClient } from "ido-client/adapters/raw";
import {
  getSystemPrompt,
  getLlmConfig,
  getIdoConnection,
  loadSessionHistory,
  formatHistoryContext,
} from "../shared.js";

export interface RawAgentContext {
  client: Awaited<ReturnType<typeof createClient>>;
  systemPrompt: string;
  llmConfig: ReturnType<typeof getLlmConfig>;
}

/**
 * Build the agent context — identical setup for park and resume.
 *
 * The raw MCP adapter doesn't use a framework agent — it exposes
 * MCP tools directly. You call `client.callTool()` to invoke Ido tools.
 */
export async function makeContext(
  mode: string = "park",
  scenario?: string,
): Promise<RawAgentContext> {
  const conn = getIdoConnection();
  const client = await createClient(conn.baseUrl, conn.apiKey);

  let systemPrompt = getSystemPrompt(mode, scenario);

  // On resume, inject prior conversation history as context
  if (mode === "resume") {
    const history = loadSessionHistory("raw");
    const context = formatHistoryContext(history);
    systemPrompt = `${systemPrompt}\n\nPrior conversation:\n${context}`;
  }

  return {
    client,
    systemPrompt,
    llmConfig: getLlmConfig(),
  };
}
