/**
 * Raw MCP — Resume callback.
 *
 * Invoked by the resume dispatcher when a human responds to a parked task.
 * Re-creates the MCP client, loads conversation history, and processes
 * the human's response.
 */

import { createClient } from "ido-client/adapters/raw";
import {
  getIdoConnection,
  getSystemPrompt,
  loadSessionHistory,
  formatHistoryContext,
  printResumeBanner,
} from "../shared.js";
import type { Task } from "../../src/models.js";

export async function onResume(
  task: Task,
  scenario?: string,
): Promise<void> {
  const conn = getIdoConnection();
  const client = await createClient(conn.baseUrl, conn.apiKey);

  try {
    const history = loadSessionHistory("raw");
    const context = formatHistoryContext(history);
    const systemPrompt = `${getSystemPrompt("resume", scenario)}\n\nPrior conversation:\n${context}`;

    const humanInput = (task.artifacts as Record<string, unknown>) ?? {};
    printResumeBanner("Raw MCP", "poll", task.id, humanInput);

    // Read the full task to get the human's response
    const readResult = await client.callTool({
      name: "ido_read_task",
      arguments: { task_id: task.id },
    });

    const content = readResult.content as Array<{ type: string; text?: string }>;
    const text = content.find((c) => c.type === "text")?.text ?? "";
    console.log(`  Task details: ${text.slice(0, 300)}`);

    // Process the human's decision
    if (humanInput["decision"] === "approved") {
      console.log("  ✅ Approved! Confirming and providing purchase steps.");
    } else {
      console.log("  ❌ Rejected. Suggesting lower-cost alternative.");
    }
  } finally {
    await client.close();
  }
}
