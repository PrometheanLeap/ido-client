/**
 * Quick smoke test — LangChain.js adapter.
 * Just connects and lists tools (no LLM needed).
 */

import { createTools } from "./src/adapters/langchain.js";

const BASE_URL = process.env["IDO_BASE_URL"] ?? "http://localhost:8645";
const API_KEY = process.env["IDO_API_KEY"] ?? "";

async function main(): Promise<void> {
  console.log(`Connecting LangChain.js adapter to ${BASE_URL}...`);

  const tools = await createTools(BASE_URL, API_KEY);

  console.log(`\nDiscovered ${tools.length} tools:\n`);
  for (const tool of tools) {
    console.log(`  • ${tool.name}`);
  }
  console.log("\n✅ LangChain.js adapter works.");
}

main().catch((err) => {
  console.error("FAILED:", err.message);
  process.exit(1);
});
