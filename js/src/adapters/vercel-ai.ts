/**
 * Vercel AI SDK adapter for Ido tools.
 *
 * Connects to the Ido MCP server via the Vercel AI SDK's native
 * `@ai-sdk/mcp` package (v2.x). The AI SDK auto-discovers all 6 Ido
 * tools with proper schemas — no manual wrapping.
 *
 * Prerequisites::
 *
 *     npm install ai @ai-sdk/mcp @ai-sdk/openai
 *
 * Usage::
 *
 *     import { createIdoTools } from "@prometheanleap/ido-client/adapters/vercel-ai";
 *     import { generateText } from "ai";
 *     import { openai } from "@ai-sdk/openai";
 *
 *     const tools = await createIdoTools("http://localhost:8645", "ido_k_...");
 *
 *     const result = await generateText({
 *       model: openai("gpt-4o"),
 *       tools,
 *       system: "Help the user. Call ido_get_skills_guide first.",
 *       prompt: "Get manager approval for a $1,200 software licence.",
 *     });
 */

import { createMCPClient } from "@ai-sdk/mcp";
import type { ToolSet } from "ai";

/**
 * Connect to the Ido MCP server and return AI SDK-compatible tools.
 *
 * The AI SDK handles tool schema discovery automatically via the MCP
 * protocol. The returned tools can be passed directly to `generateText`,
 * `streamText`, or any AI SDK function that accepts a `tools` parameter.
 */
export async function createIdoTools(
  baseUrl: string,
  apiKey: string,
): Promise<ToolSet> {
  const url = new URL("/api/v1/mcp", baseUrl).toString();

  const client = await createMCPClient({
    transport: {
      type: "http",
      url,
      headers: {
        Authorization: `Bearer ${apiKey}`,
        "X-Ido-Api-Key": apiKey,
      },
    },
  });

  return client.tools();
}
