/**
 * LangChain.js adapter for Ido tools.
 *
 * Connects to the Ido MCP server via LangChain's native MCP client
 * (`@langchain/mcp-adapters`). LangChain auto-discovers all 6 Ido tools
 * with proper schemas — no manual wrapping.
 *
 * Prerequisites::
 *
 *     npm install @langchain/mcp-adapters @langchain/core
 *
 * Usage::
 *
 *     import { createTools } from "@prometheanleap/ido-client/adapters/langchain";
 *     import { ChatOpenAI } from "@langchain/openai";
 *     import { createReactAgent } from "@langchain/langgraph/prebuilt";
 *
 *     const tools = await createTools("http://localhost:8645", "ido_k_...");
 *
 *     const agent = createReactAgent({
 *       llm: new ChatOpenAI({ model: "gpt-4o" }),
 *       tools,
 *     });
 */

import { MultiServerMCPClient } from "@langchain/mcp-adapters";

/**
 * Connect to the Ido MCP server and return LangChain-compatible tools.
 *
 * LangChain handles tool schema discovery automatically via the MCP
 * protocol. The returned tools can be passed directly to any LangChain
 * agent or chain.
 */
export async function createTools(
  baseUrl: string,
  apiKey: string,
) {
  const client = new MultiServerMCPClient({
    ido: {
      url: `${baseUrl}/api/v1/mcp`,
      transport: "http",
      headers: {
        Authorization: `Bearer ${apiKey}`,
        "X-Ido-Api-Key": apiKey,
      },
    },
  });
  return client.getTools();
}
