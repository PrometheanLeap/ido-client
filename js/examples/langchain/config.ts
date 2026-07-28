/**
 * Shared LangChain.js agent setup — used by both park and resume scripts.
 */

import { ChatOpenAI } from "@langchain/openai";
import { createReactAgent } from "@langchain/langgraph/prebuilt";
import type { AgentExecutor } from "langchain/agents";
import { createTools as createIdoTools } from "ido-client/adapters/langchain";
import {
  getSystemPrompt,
  getLlmConfig,
  getIdoConnection,
  loadSessionHistory,
  formatHistoryContext,
} from "../shared.js";

export interface LangChainContext {
  agent: AgentExecutor;
  systemPrompt: string;
}

/**
 * Build the agent with Ido tools connected via LangChain's MCP client.
 * Identical setup for park and resume.
 */
export async function makeContext(
  mode: string = "park",
  scenario?: string,
): Promise<LangChainContext> {
  const conn = getIdoConnection();
  const tools = await createIdoTools(conn.baseUrl, conn.apiKey);
  const llmConfig = getLlmConfig();

  let systemPrompt = getSystemPrompt(mode, scenario);

  if (mode === "resume") {
    const history = loadSessionHistory("langchain");
    const context = formatHistoryContext(history);
    systemPrompt = `${systemPrompt}\n\nPrior conversation:\n${context}`;
  }

  const llm = new ChatOpenAI({
    model: llmConfig.model || "gpt-4o",
    temperature: llmConfig.temperature,
    apiKey: llmConfig.apiKey || undefined,
    configuration: llmConfig.baseUrl
      ? { baseURL: llmConfig.baseUrl }
      : undefined,
  });

  const agent = createReactAgent({
    llm,
    tools,
    messageModifier: systemPrompt,
  });

  return { agent, systemPrompt };
}

/**
 * Run a single turn with the LangChain agent.
 */
export async function runAgent(
  agent: AgentExecutor,
  userPrompt: string,
): Promise<string> {
  const result = await agent.invoke({
    messages: [{ role: "user", content: userPrompt }],
  });

  const messages = result.messages as Array<{ content: string }>;
  const lastMessage = messages[messages.length - 1];
  return typeof lastMessage?.content === "string"
    ? lastMessage.content
    : JSON.stringify(lastMessage?.content ?? "");
}
