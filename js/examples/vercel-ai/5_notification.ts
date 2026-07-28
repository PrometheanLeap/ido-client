/**
 * Vercel AI SDK — Pattern 5: Notification.
 *
 * Fire-and-forget — the agent sends a notification surface and exits.
 *
 *   npx tsx examples/vercel-ai/5_notification.ts
 *
 * Requires:  npm install ai @ai-sdk/mcp @ai-sdk/openai
 */

import { generateText } from "ai";
import { createOpenAI } from "@ai-sdk/openai";
import { createIdoTools } from "ido-client/adapters/vercel-ai";
import {
  getSystemPrompt,
  getLlmConfig,
  getIdoConnection,
  printBanner,
} from "../shared.js";

const SCENARIO = process.env["IDO_SCENARIO"] ?? "expense";

async function main(): Promise<void> {
  const conn = getIdoConnection();
  const tools = await createIdoTools(conn.baseUrl, conn.apiKey);

  const llmConfig = getLlmConfig();
  const provider = createOpenAI({
    baseURL: llmConfig.baseUrl || "https://api.openai.com/v1",
    apiKey: llmConfig.apiKey || undefined,
  });

  const userPrompt =
    "Send a notification to the team: the deployment to production has completed successfully.";
  printBanner(5, "Notification", "Vercel AI SDK", userPrompt);

  const result = await generateText({
    model: provider.chat(llmConfig.model),
    tools,
    system: getSystemPrompt("notify", SCENARIO),
    prompt: userPrompt,
    temperature: llmConfig.temperature,
    maxSteps: 5,
  });
  console.log(`  Agent: ${result.text.slice(0, 300)}`);
  console.log("  Notification sent — fire and forget.");
}

main().catch(console.error);
