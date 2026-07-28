/**
 * Vercel AI SDK — Pattern 3: Inline polling.
 *
 * The LLM agent sends a surface and polls via ido_check_task until the human responds.
 * The process stays alive.
 *
 *   npx tsx examples/vercel-ai/3_internal_polling.ts
 */

import {
  getUserPrompt,
  printBanner,
} from "../shared.js";
import { makeContext, runAgent } from "./config.js";

const SCENARIO = process.env["IDO_SCENARIO"] ?? "form_demo";

async function main(): Promise<void> {
  const { tools, systemPrompt, llmConfig } = await makeContext("inline", SCENARIO);
  const userPrompt = getUserPrompt(SCENARIO);

  printBanner(3, "Inline polling", "Vercel AI SDK", userPrompt);

  const response = await runAgent(tools, systemPrompt, userPrompt, llmConfig);
  console.log(`  Agent: ${response.slice(0, 300)}`);
}

main().catch(console.error);
