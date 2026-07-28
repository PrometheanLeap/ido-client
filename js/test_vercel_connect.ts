/**
 * Quick smoke test — Vercel AI SDK adapter.
 * Just connects and lists tools (no LLM needed).
 */

import { createIdoTools } from "./src/adapters/vercel-ai.js";

const BASE_URL = process.env["IDO_BASE_URL"] ?? "http://localhost:8645";
const API_KEY = process.env["IDO_API_KEY"] ?? "";

async function main(): Promise<void> {
  console.log(`Connecting Vercel AI SDK adapter to ${BASE_URL}...`);

  const tools = await createIdoTools(BASE_URL, API_KEY);

  // Vercel AI SDK v2 returns tools as a ToolSet (record of name → tool)
  const toolNames = Object.keys(tools);
  console.log(`\nDiscovered ${toolNames.length} tools:\n`);
  for (const name of toolNames) {
    console.log(`  • ${name}`);
  }
  console.log("\n✅ Vercel AI SDK adapter works (v2).");
}

main().catch((err) => {
  console.error("FAILED:", err.message);
  process.exit(1);
});
