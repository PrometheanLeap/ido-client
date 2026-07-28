/**
 * Vercel AI SDK — Pattern 4: Inline callback.
 *
 * The agent sends a surface with a callback URL and waits for the webhook.
 * The process stays alive with a lightweight HTTP server.
 *
 *   npx tsx examples/vercel-ai/4_internal_callback.ts
 */

import * as http from "node:http";
import {
  getUserPrompt,
  getSystemPrompt,
  getIdoConnection,
  printBanner,
} from "../shared.js";
import { makeContext, runAgent } from "./config.js";

const SCENARIO = process.env["IDO_SCENARIO"] ?? "form_demo";
const PORT = Number(process.env["IDO_CALLBACK_PORT"] ?? "9000");

async function main(): Promise<void> {
  const { tools, systemPrompt, llmConfig } = await makeContext("inline", SCENARIO);
  const userPrompt = getUserPrompt(SCENARIO);

  printBanner(4, "Inline callback", "Vercel AI SDK", userPrompt);

  // Start a lightweight callback server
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

  const augmentedPrompt = `${systemPrompt}\n\nUse callback URL: http://localhost:${PORT}/webhook`;
  const response = await runAgent(tools, augmentedPrompt, userPrompt, llmConfig);
  console.log(`  Agent: ${response.slice(0, 300)}`);
  console.log("  Waiting for callback... (Ctrl+C to stop)");

  await new Promise(() => {});
}

main().catch(console.error);
