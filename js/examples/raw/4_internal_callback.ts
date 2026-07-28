/**
 * Raw MCP — Pattern 4: Inline callback.
 *
 * The agent sends a surface with a callback URL and waits for the webhook.
 * The process stays alive, running a lightweight HTTP server.
 *
 *   npx tsx examples/raw/4_internal_callback.ts
 */

import * as http from "node:http";
import { createClient } from "ido-client/adapters/raw";
import {
  getUserPrompt,
  getSystemPrompt,
  getIdoConnection,
  printBanner,
} from "../shared.js";

const SCENARIO = process.env["IDO_SCENARIO"] ?? "form_demo";
const PORT = Number(process.env["IDO_CALLBACK_PORT"] ?? "9000");

async function main(): Promise<void> {
  const conn = getIdoConnection();
  const client = await createClient(conn.baseUrl, conn.apiKey);
  const userPrompt = getUserPrompt(SCENARIO);

  printBanner(4, "Inline callback", "Raw MCP", userPrompt);

  // Create a lightweight HTTP server to receive the callback
  const server = http.createServer(async (req, res) => {
    if (req.method === "POST" && req.url === "/webhook") {
      let body = "";
      req.on("data", (chunk: Buffer) => (body += chunk.toString()));
      req.on("end", async () => {
        try {
          const payload = JSON.parse(body) as Record<string, unknown>;
          console.log(`\n  📨 Callback received: ${JSON.stringify(payload).slice(0, 200)}`);
          res.writeHead(200);
          res.end("OK");

          // Process the response
          if (payload["status"] === "COMPLETED") {
            console.log("  ✅ Human completed the form.");
          }
        } catch {
          res.writeHead(400);
          res.end("Bad request");
        }
      });
    } else {
      res.writeHead(404);
      res.end();
    }
  });

  await new Promise<void>((resolve) => server.listen(PORT, resolve));
  console.log(`  Callback server listening on port ${PORT}`);

  try {
    // 1. Get the skills guide
    await client.callTool({
      name: "ido_get_skills_guide",
      arguments: {},
    });

    // 2. Send a form with callback URL
    const result = await client.callTool({
      name: "ido_send_task",
      arguments: {
        surface_type: "form",
        surface_title: "Quick Question",
        context: "Please tell us your name and favourite colour.",
        inputs_schema: {
          properties: {
            name: { type: "string" },
            colour: { type: "string" },
          },
          required: ["name", "colour"],
        },
        configuration: {
          pushNotificationConfig: {
            url: `http://localhost:${PORT}/webhook`,
          },
        },
      },
    });

    const content = result.content as Array<{ type: string; text?: string }>;
    const text = content.find((c) => c.type === "text")?.text ?? "";
    console.log(`  Agent: ${text.slice(0, 200)}`);
    console.log("  Waiting for callback... (Ctrl+C to stop)");
  } finally {
    // Keep the server alive
    await new Promise(() => {}); // never resolves — Ctrl+C to exit
  }
}

main().catch(console.error);
