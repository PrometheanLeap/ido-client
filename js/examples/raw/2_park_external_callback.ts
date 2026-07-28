/**
 * Raw MCP — Pattern 2: Park + external callback.
 *
 * Step 1  npx tsx examples/raw/2_park_external_callback.ts
 *           Agent sends Ido surface with a callback URL and parks.
 *
 * Step 2  Start a callback server: npx tsx examples/resume.ts --callback
 *           Ido POSTs the human's response to the callback URL.
 */

import { createClient } from "ido-client/adapters/raw";
import {
  getUserPrompt,
  getSystemPrompt,
  getIdoConnection,
  printBanner,
} from "../shared.js";

const SCENARIO = process.env["IDO_SCENARIO"] ?? "expense";
const CALLBACK_URL = process.env["IDO_CALLBACK_URL"] ?? "http://localhost:9000/webhook";

async function main(): Promise<void> {
  const conn = getIdoConnection();
  const client = await createClient(conn.baseUrl, conn.apiKey);
  const userPrompt = getUserPrompt(SCENARIO);
  const systemPrompt = getSystemPrompt("park", SCENARIO);

  printBanner(2, "Park + external callback", "Raw MCP", userPrompt);

  try {
    // 1. Get the skills guide
    await client.callTool({
      name: "ido_get_skills_guide",
      arguments: {},
    });

    // 2. Send the surface with a callback URL
    const result = await client.callTool({
      name: "ido_send_task",
      arguments: {
        surface_type: "approval",
        surface_title: "GitHub Copilot Enterprise — $1,200/yr",
        context:
          "Annual licence for GitHub Copilot Enterprise. " +
          "Reduces developer boilerplate time by ~30%.",
        configuration: {
          pushNotificationConfig: {
            url: CALLBACK_URL,
          },
        },
      },
    });

    const content = result.content as Array<{ type: string; text?: string }>;
    const text = content.find((c) => c.type === "text")?.text ?? "";
    console.log(`  Agent: ${text.slice(0, 200)}`);
    console.log(`  Callback will be sent to: ${CALLBACK_URL}`);
  } finally {
    await client.close();
  }
}

main().catch(console.error);
