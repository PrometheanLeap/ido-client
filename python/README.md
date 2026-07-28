# Ido Client

Python client library for [Ido](https://ido.prometheanlep.com) — the AI-to-human interaction gateway.

An AI agent uses Ido to **pause for a human decision and resume when it arrives**.
The agent sends a surface (form, approval, or notification), parks itself, and is
woken up later with the human's typed response. The wait can be seconds or days.

---

## Surface Types

| Type | Human does | Agent gets back |
|------|-----------|-----------------|
| `form` | Fills in fields | `{field: value, ...}` |
| `approval` | Approves or rejects | `"approved"` or `"rejected"` |
| `notification` | Reads it | nothing (fire-and-forget) |

---

## Framework Adapters

Each adapter connects to the Ido MCP server using the framework's **native MCP client**
— no manual tool wrapping:

| Framework | Install | Adapter |
|-----------|---------|---------|
| LangChain | `pip install ido-client[langchain]` | `MultiServerMCPClient` |
| Google ADK | `pip install ido-client[adk]` | `McpToolset` |
| AutoGen | `pip install ido-client[autogen]` | `mcp_server_tools` |
| CrewAI | `pip install ido-client[crewai]` | `streamable_http_client` |
| PydanticAI | `pip install ido-client[pydanticai]` | `MCPToolset` |

All four expose the same 6 MCP tools to the LLM:
`ido_get_skills_guide` · `ido_send_task` · `ido_check_task` ·
`ido_list_tasks` · `ido_read_task` · `ido_answer_task`

---

## Quick Start

```bash
pip install ido-client[langchain]

export IDO_BASE_URL=http://localhost:8645
export IDO_API_KEY=ido_k_...
```

```python
import asyncio
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from ido_client.adapters.langchain import create_tools

async def main():
    tools = await create_tools(
        base_url="http://localhost:8645",
        api_key="ido_k_...",
    )
    agent = create_agent(
        model=ChatOpenAI(model="gpt-4o"),
        tools=tools,
        system_prompt=(
            "You are a helpful assistant. When you need a human decision, "
            "use the Ido tools. Once you have sent the surface, reply: TERMINATE"
        ),
    )
    await agent.ainvoke({"messages": [
        {"role": "user", "content": "Get manager approval for a $1,200 software licence."}
    ]})

asyncio.run(main())
```

The agent calls `ido_get_skills_guide`, constructs a surface, sends it, and exits.
A separate process resumes it when the manager responds.

---

## Architecture

```
  LLM (any model)
       │ calls tool
       ▼
  Framework Adapter          ←── native MCP client (no wrapping)
  (LangChain / ADK /
   AutoGen / CrewAI /
   PydanticAI)
       │ MCP over HTTP
       ▼
  Ido MCP Server             ←── /api/v1/mcp
  (your Ido instance)
       │
       ▼
  Human Web UI               ←── form / approval / notification
```

---

## Patterns

See [docs/patterns.md](docs/patterns.md) for all five patterns with Mermaid diagrams:

| # | Pattern | Production? |
|---|---------|------------|
| 1 | Park + external poll | ✅ |
| 2 | Park + external callback | ✅ |
| 3 | Inline poll (agent stays alive) | ⚠️ demo |
| 4 | Inline callback (agent stays alive) | ⚠️ demo |
| 5 | Notification (fire-and-forget) | ✅ |

---

## Running the Examples

```bash
# Install dependencies
./test.sh install

# Set env vars
export IDO_API_KEY=ido_k_...
export IDO_BASE_URL=http://localhost:8645
export IDO_USER_ID=you@example.com
export LLM_MODEL=gpt-4o              # or any OpenAI-compatible model
export LLM_API_KEY=sk-...
export LLM_BASE_URL=https://api.openai.com/v1

# Run a park scenario
python examples/langchain/1_park_external_poll.py

# Fill in the form at http://localhost:5173, then resume:
python examples/resume.py --poll --resume-script examples/langchain/_resume.py
```

---

## Testing

```bash
./test.sh unit              # Client library unit tests (no server needed)
./test.sh notify            # Send a notification (Ido server required)
./test.sh park              # Full LLM park test — all 4 frameworks
./test.sh park adk expense  # ADK only, expense approval scenario
./test.sh all               # Everything
```

Scenarios: `form_demo` (default) · `expense` (approval) · `stock` (trade form) · `reschedule` (conditional form)

---

## Protocols

The `IdoClient` supports three protocols selectable via `IdoConfig(protocol=...)`:

| Protocol | Use case |
|----------|----------|
| `rest` (default) | Standard HTTP REST |
| `a2a` | JSON-RPC agent-to-agent |
| `mcp` | Model Context Protocol (used by adapters) |
