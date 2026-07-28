/**
 * LangChain.js — Pattern 5: Notification.
 *
 * Fire-and-forget — the agent sends a notification surface and exits.
 *
 *   npx tsx examples/langchain/5_notification.ts
 *
 * Requires:  npm install @langchain/mcp-adapters @langchain/core @langchain/openai @langchain/langgraph
 */

import { ChatOpenAI } from "@langchain/openai";
import { createReactAgent } from "@langchain/langgraph/prebuilt";
import { createTools } from "ido-client/adapters/langchain";
import {
  getSystemPrompt,
  getLlmConfig,
  getIdoConnection,
  printBanner,
} from "../shared.js";

const SCENARIO = process.env["IDO_SCENARIO"] ?? "expense";

async function main(): Promise<void> {
  const conn = getIdoConnection();
  const tools = await createTools(conn.baseUrl, conn.apiKey);
  const llmConfig = getLlmConfig();

  const llm = new ChatOpenAI({
    model: llmConfig.model || "gpt-4o",
    temperature: llmConfig.temperature,
    apiKey: llmConfig.apiKey || undefined,
    configuration: llmConfig.baseUrl ? { baseURL: llmConfig.baseUrl } : undefined,
  });

  const agent = createReactAgent({
    llm,
    tools,
    messageModifier: getSystemPrompt("notify", SCENARIO),
  });

  const userPrompt =
    "Send a notification to the team: the deployment to production has completed successfully.";
  printBanner(5, "Notification", "LangChain.js", userPrompt);

  const result = await agent.invoke({
    messages: [{ role: "user", content: userPrompt }],
  });
  const messages = result.messages as Array<{ content: string }>;
  const lastMessage = messages[messages.length - 1];
  const text = typeof lastMessage?.content === "string" ? lastMessage.content : "";

  console.log(`  Agent: ${text.slice(0, 300)}`);
  console.log("  Notification sent — fire and forget.");
}

main().catch(console.error);
