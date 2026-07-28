/**
 * Raw MCP — Pattern 1: Park + external poll.
 *
 * Step 1  npx tsx examples/raw/1_park_external_poll.ts
 *           Agent sends Ido surface and parks.
 *
 * Step 2  npx tsx examples/resume.ts --poll \\
 *             --resume-script examples/raw/resume.ts
 *           Polls Ido, detects completed task, resumes the agent
 *           with the human's response.
 */

import * as path from "node:path";

// Allow running from any directory
import { createClient } from "ido-client/adapters/raw";
import {
  getUserPrompt,
  getSystemPrompt,
  getIdoConnection,
  getIdoWebUrl,
  saveSessionHistory,
  printBanner,
} from "../shared.js";

const SCENARIO = process.env["IDO_SCENARIO"] ?? "expense";

async function main(): Promise<void> {
  const conn = getIdoConnection();
  const client = await createClient(conn.baseUrl, conn.apiKey);
  const userPrompt = getUserPrompt(SCENARIO);
  const systemPrompt = getSystemPrompt("park", SCENARIO);

  printBanner(1, "Park + external poll", "Raw MCP", userPrompt);

  try {
    // 1. Get the skills guide
    const guide = await client.callTool({
      name: "ido_get_skills_guide",
      arguments: {},
    });
    console.log("  Skills guide loaded.");

    // 2. Send the surface (expense approval)
    const result = await client.callTool({
      name: "ido_send_task",
      arguments: {
        surface_type: "approval",
        surface_title: "GitHub Copilot Enterprise — $1,200/yr",
        context:
          "Annual licence for GitHub Copilot Enterprise. " +
          "Reduces developer boilerplate time by ~30%; pays back in under two weeks per developer. " +
          "Vendor: GitHub/Microsoft. Cost: $1,200/year.",
      },
    });

    const content = result.content as Array<{ type: string; text?: string }>;
    const text = content.find((c) => c.type === "text")?.text ?? "";
    console.log(`  Agent: ${text.slice(0, 200)}`);

    // Save minimal history for resume
    const history = [
      { role: "user", content: userPrompt },
      { role: "assistant", content: text },
    ];
    saveSessionHistory("raw", history);

    console.log(`  Fill in the form at ${getIdoWebUrl()}`);
    console.log(
      `  Then run: npx tsx examples/resume.ts --poll --resume-script examples/raw/resume.ts`,
    );
  } finally {
    await client.close();
  }
}

main().catch(console.error);
