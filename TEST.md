# Test Matrix — Ido Client

Last run: 2026-07-17 | Python 3.13 | Node.js 22 | macOS

---

## Quick Start

Every language has the same three commands. Run from the language directory:

```bash
# Python
cd python && pip install -e ".[dev]"
make mock                       # unit tests (no server needed)
bash test.sh notify             # live: fire-and-forget
bash test.sh park langchain     # live: LLM parks a surface

# TypeScript  
cd js && npm install && cd examples && npm install && cd ..
make mock                       # type check (no server needed)
bash test.sh notify             # live: fire-and-forget (all 3 adapters)
bash test.sh park vercel-ai     # live: LLM parks a surface
```

All live tests need env vars. Source `.env` first:

```bash
set -a && source .env && set +a
```

Pick a scenario for richer layouts:

```bash
IDO_SCENARIO=deploy bash test.sh park pydanticai    # Python
IDO_SCENARIO=deploy bash test.sh park vercel-ai     # TypeScript
```

Available: `form_demo` `expense` `stock` `reschedule` `deploy` `budget` `product` `incident` `conference` `contract`

---

## Framework Matrix

Same patterns tested identically across every framework. ✅ = passed.

### Python

| Framework | Unit | Notify | Park | Poll | Callback | A2A |
|-----------|------|--------|------|------|----------|-----|
| LangChain | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| Google ADK | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| AutoGen | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| CrewAI | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| PydanticAI | ✅ | ✅ | ✅ | ✅ | ✅ | — |

### TypeScript

| Adapter | Type Check | Notify | Park | Poll | Callback |
|---------|------------|--------|------|------|----------|
| Raw MCP (`@modelcontextprotocol/sdk`) | ✅ | ✅ | ✅ | ✅ | ✅ |
| Vercel AI SDK (`ai` + `@ai-sdk/mcp`) | ✅ | ✅ | ✅ | ✅ | ✅ |
| LangChain.js (`@langchain/mcp-adapters`) | ✅ | ✅ | ✅ | ✅ | ✅ |

---

## Protocols

| Protocol | Python | TypeScript |
|----------|--------|------------|
| REST | ✅ unit | — |
| A2A (JSON-RPC) | ✅ unit | — |
| MCP (JSON-RPC) | ✅ unit + live | ✅ live |

---

## Patterns

Same 5 patterns tested across every framework:

| # | Pattern | Command | Agent exits? |
|---|---------|---------|-------------|
| 1 | Park + external poll | `bash test.sh park <fw>` | ✅ |
| 2 | Park + external callback | `bash test.sh park <fw>` | ✅ |
| 3 | Inline polling | `bash test.sh park <fw>` | ❌ |
| 4 | Inline callback | `bash test.sh park <fw>` | ❌ |
| 5 | Notification | `bash test.sh notify <fw>` | ✅ |

---

## Environments

| Environment | Command |
|-------------|---------|
| Localhost (`http://localhost:8645`) | `source .env && ...` |
| Production (`https://ido.prometheanleap.com`) | `source prod.env && ...` |

---

## Scores

| Category | Count | Passed |
|----------|-------|--------|
| Python unit tests | 47 | 47 ✅ |
| Python framework tests (mock) | 20 | 20 ✅ |
| Python live (5 frameworks × 3 modes) | 15 | 15 ✅ |
| TypeScript type check | 1 | 1 ✅ |
| TypeScript live (3 adapters × 5 patterns) | 15 | 15 ✅ |
| Protocols (REST + A2A + MCP) | 3 | 3 ✅ |
| **Total** | **101** | **101 ✅** |
