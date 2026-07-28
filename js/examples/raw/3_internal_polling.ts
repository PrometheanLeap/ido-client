/**
 * Raw MCP — Pattern 3: Inline polling.
 *
 * The agent sends a surface and polls in a loop until the human responds.
 * The process stays alive — suitable for fast-turnaround interactions.
 *
 *   npx tsx examples/raw/3_internal_polling.ts
 */

import { createClient } from "ido-client/adapters/raw";
import {
  getUserPrompt,
  getSystemPrompt,
  getIdoConnection,
  printBanner,
} from "../shared.js";

const SCENARIO = process.env["IDO_SCENARIO"] ?? "form_demo";
const POLL_INTERVAL = Number(process.env["IDO_POLL_INTERVAL"] ?? "2000");
const TIMEOUT = Number(process.env["IDO_TIMEOUT"] ?? "300000");

async function main(): Promise<void> {
  const conn = getIdoConnection();
  const client = await createClient(conn.baseUrl, conn.apiKey);
  const userPrompt = getUserPrompt(SCENARIO);

  printBanner(3, "Inline polling", "Raw MCP", userPrompt);

  try {
    // 1. Get the skills guide
    await client.callTool({
      name: "ido_get_skills_guide",
      arguments: {},
    });

    // 2. Send a form
    const sendResult = await client.callTool({
      name: "ido_send_task",
      arguments: {
        surface_type: "form",
        surface_title: "Quick Question",
        context: "Please tell us your name and favourite colour.",
        inputs_schema: {
          properties: {
            name: { type: "string", description: "Your name" },
            colour: { type: "string", description: "Your favourite colour" },
          },
          required: ["name", "colour"],
        },
      },
    });

    const sendContent = sendResult.content as Array<{ type: string; text?: string }>;
    const sendText = sendContent.find((c) => c.type === "text")?.text ?? "";
    console.log(`  Agent: ${sendText.slice(0, 200)}`);

    // Extract task_id from the JSON response
    let taskId = "";
    try {
      const parsed = JSON.parse(sendText) as Record<string, unknown>;
      taskId = String(parsed["task_id"] ?? "");
    } catch {
      // fallback: try regex
      const taskIdMatch = sendText.match(/task_id[=:]?\s*['"]?([a-zA-Z0-9_-]+)/);
      taskId = taskIdMatch?.[1] ?? "";
    }

    if (!taskId) {
      console.log("  Could not extract task_id — exiting.");
      return;
    }

    // 3. Poll until the human responds
    console.log(`  Polling task ${taskId.slice(0, 16)}... (Ctrl+C to stop)`);
    const deadline = Date.now() + TIMEOUT;
    const terminalStatuses = ["TASK_STATE_COMPLETED", "TASK_STATE_REJECTED", "TASK_STATE_CANCELLED", "TASK_STATE_FAILED"];

    while (Date.now() < deadline) {
      const checkResult = await client.callTool({
        name: "ido_check_task",
        arguments: { task_id: taskId },
      });

      const checkContent = checkResult.content as Array<{ type: string; text?: string }>;
      const checkText = checkContent.find((c) => c.type === "text")?.text ?? "";

      // Parse JSON to check status field accurately
      try {
        const parsed = JSON.parse(checkText) as Record<string, unknown>;
        const status = String(parsed["status"] ?? "");
        if (terminalStatuses.includes(status)) {
          console.log(`\n  ✅ Task resolved: ${status}`);
          console.log(`  Response: ${checkText.slice(0, 300)}`);
          break;
        }
      } catch {
        // fallback: check text
        if (checkText.toLowerCase().includes('"status":"task_state_completed"')) {
          console.log(`\n  ✅ Human responded: ${checkText.slice(0, 200)}`);
          break;
        }
      }

      await new Promise((r) => setTimeout(r, POLL_INTERVAL));
      process.stdout.write(".");
    }

    if (Date.now() >= deadline) {
      console.log(`\n  ⏰ Timeout — human did not respond in time.`);
    }
  } finally {
    await client.close();
  }
}

main().catch(console.error);
