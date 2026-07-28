# Ido Client

Python library connecting AI agent frameworks to the Ido HITL gateway.

## Source

```
src/ido_client/
├── client.py        IdoClient — high-level entry point
├── config.py        IdoConfig · IDO_API_KEY_HEADER constant
├── models.py        Surface, Task, CreateSurfaceRequest, CallbackPayload
├── protocols.py     REST / A2A (JSON-RPC) / MCP protocol implementations
├── tools.py         IdoTool — 6 MCP tools, TOOLS registry
├── resume.py        InterruptResume helper (Python-only, not MCP)
├── callback.py      CallbackServer, QueuedHandler
├── exceptions.py    IdoError, IdoAuthError, IdoTimeoutError
└── adapters/
    ├── langchain.py  MultiServerMCPClient → MCP HTTP
    ├── adk.py        McpToolset → MCP HTTP
    ├── autogen.py    mcp_server_tools → MCP HTTP
    ├── crewai.py     streamable_http_client → MCP HTTP
    └── pydanticai.py MCPToolset → MCP HTTP
```

## MCP Tools (6, matching Ido server)

| Tool | Purpose |
|------|---------|
| `ido_get_skills_guide` | Component catalog + templates. Call first. |
| `ido_send_task` | Create surface (form / approval / notification) |
| `ido_check_task` | Poll task status |
| `ido_list_tasks` | List all tasks |
| `ido_read_task` | Full surface details |
| `ido_answer_task` | Submit response (agent-as-human) |

## Examples

```
examples/
├── _shared.py          Scenarios, LLM config, connection helpers
├── resume.py           Framework-agnostic poll / callback dispatcher
├── {framework}/
│   ├── _config.py      Shared agent setup (park + resume use same fn)
│   ├── 1_park_external_poll.py
│   ├── 2_park_external_callback.py
│   ├── 3_internal_polling.py
│   ├── 4_internal_callback.py
│   ├── 5_notification.py
│   └── _resume.py      on_resume() callback
```

## Testing

```bash
./test.sh unit              # Unit tests (no server)
./test.sh install           # Install framework deps
./test.sh park              # LLM park test, all frameworks
./test.sh park adk expense  # One framework + scenario
./test.sh notify            # Notification test
./test.sh all               # Everything
./test.sh clean             # Remove artefacts
```
