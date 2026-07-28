/**
 * Vercel AI SDK — Pattern 2: Park + external callback.
 *
 * Step 1  npx tsx examples/vercel-ai/2_park_external_callback.ts
 *           Agent sends Ido surface with a callback URL and parks.
 *
 * Step 2  Start a callback server: npx tsx examples/resume.ts --callback
 */

import {
  getUserPrompt,
  printBanner,
} from "../shared.js";
import { makeContext, runAgent } from "./config.js";

const SCENARIO = process.env["IDO_SCENARIO"] ?? "expense";
const CALLBACK_URL = process.env["IDO_CALLBACK_URL"] ?? "http://localhost:9000/webhook";

async function main(): Promise<void> {
  const { tools, systemPrompt, llmConfig } = await makeContext("park", SCENARIO);
  const userPrompt = getUserPrompt(SCENARIO);

  printBanner(2, "Park + external callback", "Vercel AI SDK", userPrompt);

  // Augment system prompt with callback URL
  const augmentedPrompt = `${systemPrompt}\n\nUse callback URL: ${CALLBACK_URL}`;

  const response = await runAgent(tools, augmentedPrompt, userPrompt, llmConfig);
  console.log(`  Agent: ${response.slice(0, 200)}`);
  console.log(`  Callback will be sent to: ${CALLBACK_URL}`);
}

main().catch(console.error);
