/**
 * LangChain.js — Pattern 2: Park + external callback.
 *
 * Step 1  npx tsx examples/langchain/2_park_external_callback.ts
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
  const { agent } = await makeContext("park", SCENARIO);
  const userPrompt = `${getUserPrompt(SCENARIO)}\n\nUse callback URL: ${CALLBACK_URL}`;

  printBanner(2, "Park + external callback", "LangChain.js", userPrompt);

  const response = await runAgent(agent, userPrompt);
  console.log(`  Agent: ${response.slice(0, 200)}`);
  console.log(`  Callback will be sent to: ${CALLBACK_URL}`);
}

main().catch(console.error);
