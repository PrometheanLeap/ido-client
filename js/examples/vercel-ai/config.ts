/**
 * Shared Vercel AI SDK agent setup — used by both park and resume scripts.
 */

import { generateText, type ToolSet } from "ai";
import { createOpenAI } from "@ai-sdk/openai";
import { createIdoTools } from "ido-client/adapters/vercel-ai";
import {
  getSystemPrompt,
  getLlmConfig,
  getIdoConnection,
  loadSessionHistory,
  formatHistoryContext,
} from "../shared.js";

export interface VercelAiContext {
  tools: ToolSet;
  systemPrompt: string;
  llmConfig: ReturnType<typeof getLlmConfig>;
}

/**
 * Build the agent context with Ido tools connected via the Vercel AI SDK.
 * Identical setup for park and resume.
 */
export async function makeContext(
  mode: string = "park",
  scenario?: string,
): Promise<VercelAiContext> {
  const conn = getIdoConnection();
  const tools = await createIdoTools(conn.baseUrl, conn.apiKey);

  let systemPrompt = getSystemPrompt(mode, scenario);

  if (mode === "resume") {
    const history = loadSessionHistory("vercel-ai");
    const context = formatHistoryContext(history);
    systemPrompt = `${systemPrompt}\n\nPrior conversation:\n${context}`;
  }

  return {
    tools,
    systemPrompt,
    llmConfig: getLlmConfig(),
  };
}

/**
 * Run a single turn with the Vercel AI SDK.
 */
export async function runAgent(
  tools: ToolSet,
  systemPrompt: string,
  userPrompt: string,
  llmConfig: ReturnType<typeof getLlmConfig>,
): Promise<string> {
  const provider = createOpenAI({
    baseURL: llmConfig.baseUrl || "https://api.openai.com/v1",
    apiKey: llmConfig.apiKey || undefined,
  });

  const result = await generateText({
    model: provider.chat(llmConfig.model),
    tools,
    system: systemPrompt,
    prompt: userPrompt,
    temperature: llmConfig.temperature,
    maxSteps: 10, // allow multi-step tool calling
  });

  return result.text;
}
