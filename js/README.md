# Ido Client — TypeScript

TypeScript client library for [Ido](https://ido.prometheanlep.com) — the AI-to-human interaction gateway.

An AI agent uses Ido to **pause for a human decision and resume when it arrives**.
The agent sends a surface (form, approval, or notification), parks itself, and is
woken up later with the human's typed response.

## Surface Types

| Type | Human does | Agent gets back |
|------|-----------|-----------------|
| `form` | Fills in fields | `{field: value, ...}` |
| `approval` | Approves or rejects | `"approved"` or `"rejected"` |
| `notification` | Reads it | nothing (fire-and-forget) |

## Framework Adapters

Each adapter connects to the Ido MCP server using the framework's **native MCP client**
— no manual tool wrapping:

| Framework | Install | Adapter |
|-----------|---------|---------|
| Raw MCP SDK | `npm install @modelcontextprotocol/sdk` | `Client` + `StreamableHTTPClientTransport` |
| Vercel AI SDK | `npm install ai @ai-sdk/mcp` | `createMCPTools()` |
| LangChain.js | `npm install @langchain/mcp-adapters` | `MultiServerMCPClient` |

All three expose the same 6 MCP tools to the LLM:
`ido_get_skills_guide` · `ido_send_task` · `ido_check_task` ·
`ido_list_tasks` · `ido_read_task` · `ido_answer_task`

## Quick Start

```bash
npm install @prometheanleap/ido-client @modelcontextprotocol/sdk

export IDO_BASE_URL=http://localhost:8645
export IDO_API_KEY=ido_k_...
```

### Raw MCP SDK

```typescript
import { createClient } from "@prometheanleap/ido-client/adapters/raw";

const client = await createClient(
  process.env.IDO_BASE_URL!,
  process.env.IDO_API_KEY!,
);

// List all 6 Ido tools
const tools = await client.listTools();

// Call a tool
const result = await client.callTool({
  name: "ido_get_skills_guide",
  arguments: {},
});
```

### Vercel AI SDK

```typescript
import { createIdoTools } from "@prometheanleap/ido-client/adapters/vercel-ai";
import { generateText } from "ai";
import { openai } from "@ai-sdk/openai";

const tools = await createIdoTools(
  process.env.IDO_BASE_URL!,
  process.env.IDO_API_KEY!,
);

const result = await generateText({
  model: openai("gpt-4o"),
  tools,
  system: "Help the user. Call ido_get_skills_guide first.",
  prompt: "Get manager approval for a $1,200 software licence.",
});
```

### LangChain.js

```typescript
import { createTools } from "@prometheanleap/ido-client/adapters/langchain";
import { ChatOpenAI } from "@langchain/openai";
import { createReactAgent } from "@langchain/langgraph/prebuilt";

const tools = await createTools(
  process.env.IDO_BASE_URL!,
  process.env.IDO_API_KEY!,
);

const agent = createReactAgent({
  llm: new ChatOpenAI({ model: "gpt-4o" }),
  tools,
});
```

## Architecture

```
  LLM (any model)
       │ calls tool
       ▼
  Framework Adapter          ←── native MCP client (no wrapping)
  (Raw MCP / Vercel AI /
   LangChain.js)
       │ MCP over HTTP
       ▼
  Ido MCP Server             ←── /api/v1/mcp
  (your Ido instance)
       │
       ▼
  Human Web UI               ←── form / approval / notification
```

## Examples

```bash
# Raw MCP SDK
npx tsx examples/raw/1_park_external_poll.ts
npx tsx examples/raw/5_notification.ts

# Vercel AI SDK
npx tsx examples/vercel-ai/1_park_external_poll.ts

# LangChain.js
npx tsx examples/langchain/1_park_external_poll.ts
```

See [`docs/patterns.md`](../docs/patterns.md) for the full pattern catalog.
