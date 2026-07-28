/**
 * LangChain.js — Pattern 1: Park + external poll.
 *
 * Step 1  npx tsx examples/langchain/1_park_external_poll.ts
 *           Agent sends Ido surface and parks.
 *
 * Step 2  npx tsx examples/resume.ts --poll \
 *             --resume-script examples/langchain/resume.ts
 *           Polls Ido, detects completed task, resumes the agent
 *           with the human's response.
 *
 * Requires:  npm install @langchain/mcp-adapters @langchain/core @langchain/openai @langchain/langgraph
 */

import { ChatOpenAI } from "@langchain/openai";
import { createReactAgent } from "@langchain/langgraph/prebuilt";
import { createTools } from "ido-client/adapters/langchain";
import {
  getSystemPrompt,
  getLlmConfig,
  getUserPrompt,
  getIdoConnection,
  getIdoWebUrl,
  saveSessionHistory,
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
    messageModifier: getSystemPrompt("park", SCENARIO),
  });

  const userPrompt = getUserPrompt(SCENARIO);
  printBanner(1, "Park + external poll", "LangChain.js", userPrompt);

  const result = await agent.invoke({
    messages: [{ role: "user", content: userPrompt }],
  });
  const messages = result.messages as Array<{ content: string }>;
  const lastMessage = messages[messages.length - 1];
  const text = typeof lastMessage?.content === "string" ? lastMessage.content : "";

  console.log(`  Agent: ${text.slice(0, 200)}`);
  saveSessionHistory("langchain", [
    { role: "user", content: userPrompt },
    { role: "assistant", content: text },
  ]);

  console.log(`  Fill in the form at ${getIdoWebUrl()}`);
  console.log(`  Then run: npx tsx examples/resume.ts --poll --resume-script examples/langchain/resume.ts`);
}

main().catch(console.error);
