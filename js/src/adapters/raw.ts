/**
 * Raw MCP adapter for Ido tools.
 *
 * Connects to the Ido MCP server via the official
 * `@modelcontextprotocol/sdk`. This is the lowest-level adapter —
 * use it when you're rolling your own agent stack with no framework,
 * or as a reference for how to connect any MCP client to Ido.
 *
 * Prerequisites::
 *
 *     npm install @modelcontextprotocol/sdk
 *
 * Usage::
 *
 *     import { createClient } from "@prometheanleap/ido-client/adapters/raw";
 *
 *     const client = await createClient("http://localhost:8645", "ido_k_...");
 *     const tools = await client.listTools();
 *     // tools is a list of { name, description, inputSchema }
 */

import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";

export interface MCPTool {
  name: string;
  description?: string;
  inputSchema: Record<string, unknown>;
}

/**
 * Connect to the Ido MCP server and return a configured MCP `Client`.
 *
 * The client auto-discovers all 6 Ido tools via the MCP protocol —
 * no manual wrapping, no schema building.
 */
export async function createClient(
  baseUrl: string,
  apiKey: string,
): Promise<Client> {
  const url = new URL("/api/v1/mcp", baseUrl);

  const transport = new StreamableHTTPClientTransport(url, {
    requestInit: {
      headers: {
        Authorization: `Bearer ${apiKey}`,
        "X-Ido-Api-Key": apiKey,
      },
    },
  });

  const client = new Client(
    { name: "ido-client", version: "0.1.0" },
    { capabilities: {} },
  );

  await client.connect(transport);
  return client;
}

/**
 * Convenience — connect, list all Ido tools, and return them as
 * a flat array of `{ name, description, inputSchema }`.
 */
export async function listIdoTools(
  baseUrl: string,
  apiKey: string,
): Promise<MCPTool[]> {
  const client = await createClient(baseUrl, apiKey);
  try {
    const result = await client.listTools();
    return result.tools.map((t) => ({
      name: t.name,
      description: t.description,
      inputSchema: t.inputSchema as Record<string, unknown>,
    }));
  } finally {
    await client.close();
  }
}
