/**
 * Vercel AI SDK — Pattern 1: Park + external poll.
 *
 * Step 1  npx tsx examples/vercel-ai/1_park_external_poll.ts
 *           Agent sends Ido surface and parks.
 *
 * Step 2  npx tsx examples/resume.ts --poll \
 *             --resume-script examples/vercel-ai/resume.ts
 *           Polls Ido, detects completed task, resumes the agent
 *           with the human's response.
 *
 * Requires:  npm install ai @ai-sdk/mcp @ai-sdk/openai
 */

import { generateText } from "ai";
import { createOpenAI } from "@ai-sdk/openai";
import { createIdoTools } from "ido-client/adapters/vercel-ai";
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
  const tools = await createIdoTools(conn.baseUrl, conn.apiKey);

  const llmConfig = getLlmConfig();
  const provider = createOpenAI({
    baseURL: llmConfig.baseUrl || "https://api.openai.com/v1",
    apiKey: llmConfig.apiKey || undefined,
  });

  const systemPrompt = getSystemPrompt("park", SCENARIO);
  const userPrompt = getUserPrompt(SCENARIO);
  printBanner(1, "Park + external poll", "Vercel AI SDK", userPrompt);

  const result = await generateText({
    model: provider.chat(llmConfig.model),
    tools,
    system: systemPrompt,
    prompt: userPrompt,
    temperature: llmConfig.temperature,
    maxSteps: 10,
  });
  console.log(`  Agent: ${result.text.slice(0, 200)}`);

  const history = [
    { role: "user", content: userPrompt },
    { role: "assistant", content: result.text },
  ];
  saveSessionHistory("vercel-ai", history);

  console.log(`  Fill in the form at ${getIdoWebUrl()}`);
  console.log(`  Then run: npx tsx examples/resume.ts --poll --resume-script examples/vercel-ai/resume.ts`);
}

main().catch(console.error);
