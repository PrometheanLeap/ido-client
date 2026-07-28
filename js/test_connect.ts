/**
 * Quick smoke test — connect to Ido MCP and list/discover tools.
 *
 * Usage: npx tsx js/test_connect.ts
 */

import { createClient } from "./src/adapters/raw.js";

const BASE_URL = process.env["IDO_BASE_URL"] ?? "http://localhost:8645";
const API_KEY = process.env["IDO_API_KEY"] ?? "";

async function main(): Promise<void> {
  console.log(`Connecting to ${BASE_URL}...`);

  const client = await createClient(BASE_URL, API_KEY);

  try {
    // List all tools
    const result = await client.listTools();
    console.log(`\nDiscovered ${result.tools.length} tools:\n`);
    for (const tool of result.tools) {
      console.log(`  • ${tool.name}`);
      console.log(`    ${tool.description?.slice(0, 100) ?? "(no description)"}`);
      console.log();
    }

    // Call ido_get_skills_guide
    console.log("Calling ido_get_skills_guide...");
    const guide = await client.callTool({
      name: "ido_get_skills_guide",
      arguments: {},
    });
    const content = guide.content as Array<{ type: string; text?: string }>;
    const text = content.find((c) => c.type === "text")?.text ?? "";
    console.log(`\nSkills guide (first 500 chars):\n${text.slice(0, 500)}`);
  } finally {
    await client.close();
  }
}

main().catch((err) => {
  console.error("FAILED:", err.message);
  process.exit(1);
});
