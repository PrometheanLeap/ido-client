/**
 * Raw MCP — Pattern 5: Notification.
 *
 * Fire-and-forget — the agent sends a notification surface and exits immediately.
 * No response from the human is expected.
 *
 *   npx tsx examples/raw/5_notification.ts
 */

import { createClient } from "ido-client/adapters/raw";
import {
  getUserPrompt,
  getIdoConnection,
  printBanner,
} from "../shared.js";

const SCENARIO = process.env["IDO_SCENARIO"] ?? "expense";

async function main(): Promise<void> {
  const conn = getIdoConnection();
  const client = await createClient(conn.baseUrl, conn.apiKey);

  const userPrompt =
    "Send a notification to the team: the deployment to production has completed successfully.";

  printBanner(5, "Notification", "Raw MCP", userPrompt);

  try {
    // 1. Get the skills guide
    await client.callTool({
      name: "ido_get_skills_guide",
      arguments: {},
    });

    // 2. Send a notification (no wait needed)
    const result = await client.callTool({
      name: "ido_send_task",
      arguments: {
        surface_type: "notification",
        surface_title: "Deployment Complete ✅",
        context:
          "The production deployment of v2.4.1 has completed successfully. " +
          "All health checks pass. Monitoring dashboards are green.",
        severity: "success",
      },
    });

    const content = result.content as Array<{ type: string; text?: string }>;
    const text = content.find((c) => c.type === "text")?.text ?? "";
    console.log(`  Agent: ${text.slice(0, 200)}`);
    console.log("  Notification sent — fire and forget.");
  } finally {
    await client.close();
  }
}

main().catch(console.error);
