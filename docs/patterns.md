# Ido Agent Patterns

Five patterns for connecting an AI agent to the Ido human-in-the-loop gateway,
ordered by production-readiness.

---

## Quick Reference

| # | Pattern | Agent exits? | Production-Grade | When to use |
|---|---------|-------------|-----------------|-------------|
| 1 | Park + external poll | ✅ Yes | ✅ Yes | Tasks that take minutes to days |
| 2 | Park + external callback | ✅ Yes | ✅ Yes | Same as 1, webhook instead of poll |
| 3 | Inline poll | ❌ No | ⚠️ Demo/dev | Fast interactions, process stays alive |
| 4 | Inline callback | ❌ No | ⚠️ Demo/dev | Same as 3, webhook variant |
| 5 | Notification | ✅ Yes | ✅ Yes | Fire-and-forget, no response needed |

---

## Surface Types

| `surface_type` | Human responds with | Agent receives on resume | Typical use |
|----------------|--------------------|--------------------------|--------------------|
| `form` | Filled-in fields | `user_input: {field: value, ...}` | Collect structured data |
| `approval` | Approve or reject | `decision: "approved" \| "rejected"` | Gate / authorisation |
| `notification` | Nothing | — | Inform human, no reply needed |

---

## MCP Tool Registry

All four adapters connect to the Ido MCP server and discover the same 6 tools:

| Tool | Description |
|------|-------------|
| `ido_get_skills_guide` | Returns component catalog, templates, and validation rules. **Call first.** |
| `ido_send_task` | Create a surface (form / approval / notification). Returns `task_id`. |
| `ido_check_task` | Poll a task's current status and result. |
| `ido_list_tasks` | List all tasks for this API key. |
| `ido_read_task` | Read full surface details including components and schema. |
| `ido_answer_task` | Submit a response (agent-as-human pattern). |

> **Park** = call `ido_send_task` then stop (TERMINATE). No special tool needed.
> **Inline wait** = call `ido_send_task` then poll with `ido_check_task` until complete.

---

## Framework Adapter Matrix

| Framework | Adapter | Tool discovery | State persistence |
|-----------|---------|----------------|-------------------|
| **LangChain** | `MultiServerMCPClient` (langchain-mcp-adapters) | MCP HTTP | LangGraph checkpointer (SQLite or custom) |
| **ADK** | `McpToolset` (google-adk) | MCP HTTP | InMemory — re-inject context on resume |
| **AutoGen** | `mcp_server_tools` (autogen-ext) | MCP HTTP | InMemory — re-inject context on resume |
| **CrewAI** | `streamable_http_client` (mcp) | MCP HTTP | InMemory — re-inject context on resume |
| **PydanticAI** | `MCPToolset` (pydantic-ai) | MCP HTTP | InMemory — re-inject context on resume |

> Only LangChain (via LangGraph) persists the full conversation graph across restarts.

---

## Task State Lifecycle

```mermaid
stateDiagram-v2
    direction LR
    [*] --> INPUT_REQUIRED : ido_send_task
    INPUT_REQUIRED --> COMPLETED  : human fills form / approves
    INPUT_REQUIRED --> REJECTED   : human rejects
    INPUT_REQUIRED --> CANCELLED  : agent or system cancels
    INPUT_REQUIRED --> FAILED     : surface expires

    COMPLETED  --> [*] : resume agent with user_input
    REJECTED   --> [*] : resume agent with decision=rejected
    CANCELLED  --> [*] : resume agent (cancelled)
    FAILED     --> [*] : resume agent (expired)
```

---

## Pattern 1 — Park + External Poll

**Production.** Agent sends a surface and exits. An external process polls Ido,
detects completion, and resumes the agent with the human's response.

```mermaid
sequenceDiagram
    actor User
    participant Agent as Agent (park)
    participant State as Agent State
    participant Poll as resume.py --poll
    participant Ido as Ido Server
    participant Human as Human (Web UI)

    rect rgb(235, 245, 255)
        note over Agent,Ido: Phase 1 — Park
        User->>Agent: task prompt
        Agent->>Ido: ido_get_skills_guide
        Agent->>Ido: ido_send_task (form / approval)
        Ido-->>Agent: task_id · INPUT_REQUIRED
        Agent->>State: save conversation context
        note over Agent: exits (TERMINATE)
    end

    rect rgb(255, 248, 235)
        note over Human,Ido: Phase 2 — Human acts (agent is gone)
        Human->>Ido: submits form / approves
        note over Ido: COMPLETED
    end

    rect rgb(235, 255, 240)
        note over Poll,Agent: Phase 3 — Resume
        loop every 2 s
            Poll->>Ido: ido_check_task
            Ido-->>Poll: COMPLETED ✓
        end
        Poll->>State: load context
        Poll->>Agent: restart with human's response
        Agent-->>User: continues task
    end
```

**Run:** `python examples/{framework}/1_park_external_poll.py`
**Resume:** `python examples/resume.py --poll --resume-script examples/{framework}/_resume.py`

---

## Pattern 2 — Park + External Callback

**Production.** Same as Pattern 1 but uses a webhook instead of polling.
Ido POSTs to the webhook the moment the human responds — zero polling latency.

```mermaid
sequenceDiagram
    actor User
    participant Agent as Agent (park)
    participant State as Agent State
    participant CB as resume.py --listen (:8000)
    participant Ido as Ido Server
    participant Human as Human (Web UI)

    rect rgb(235, 245, 255)
        note over Agent,Ido: Phase 1 — Park
        User->>Agent: task prompt
        Agent->>Ido: ido_send_task (form / approval)
        Ido-->>Agent: task_id · INPUT_REQUIRED
        Agent->>State: save context
        note over Agent: exits (TERMINATE)
    end

    rect rgb(255, 248, 235)
        Human->>Ido: submits form / approves
        note over Ido: COMPLETED
        Ido->>CB: POST /callback {task_id, user_input, status}
    end

    rect rgb(235, 255, 240)
        CB->>State: load context
        CB->>Agent: restart with human's response
        Agent-->>User: continues task
    end
```

**Run:** `python examples/{framework}/2_park_external_callback.py`
**Resume:** `python examples/resume.py --listen --resume-script examples/{framework}/_resume.py`

---

## Pattern 3 — Inline Poll

**Demo / development only.** Agent sends a surface and polls `ido_check_task` in a
loop until the human responds. Process stays alive the whole time.

```mermaid
sequenceDiagram
    actor User
    participant Agent as Agent (alive)
    participant State as Agent State
    participant Ido as Ido Server
    participant Human as Human (Web UI)

    User->>Agent: task prompt
    Agent->>Ido: ido_get_skills_guide
    Agent->>Ido: ido_send_task (form)
    Ido-->>Agent: task_id · INPUT_REQUIRED
    Agent->>State: hold context in memory

    loop poll every ~2 s
        Agent->>Ido: ido_check_task(task_id)
        Ido-->>Agent: INPUT_REQUIRED...
    end

    Human->>Ido: submits form
    note over Ido: COMPLETED

    Agent->>Ido: ido_check_task(task_id)
    Ido-->>Agent: COMPLETED · user_input={...}
    Agent-->>User: continues task
```

**Run:** `python examples/{framework}/3_internal_polling.py`

---

## Pattern 4 — Inline Callback

**Demo / development only.** Agent runs a local webhook in-process. Ido POSTs
to it when the human responds — no polling delay. Same production limitations as
Pattern 3.

```mermaid
sequenceDiagram
    actor User
    participant Agent as Agent (alive)
    participant State as Agent State
    participant CB as Local Webhook (:8000)
    participant Ido as Ido Server
    participant Human as Human (Web UI)

    User->>Agent: task prompt
    Agent->>CB: start webhook server
    Agent->>Ido: ido_send_task (form, pushNotificationConfig.url=:8000)
    Ido-->>Agent: task_id · INPUT_REQUIRED
    Agent->>State: hold context in memory
    note over Agent: waiting...

    Human->>Ido: submits form
    note over Ido: COMPLETED
    Ido->>CB: POST /callback {task_id, user_input, status}
    CB->>State: restore context
    CB->>Agent: unblocks with human's response

    Agent-->>User: continues task
```

**Run:** `python examples/{framework}/4_internal_callback.py`

---

## Pattern 5 — Notification

**Production.** Agent sends a one-way notification to the human — fire-and-forget.
No response expected. Agent continues immediately.

```mermaid
sequenceDiagram
    actor User
    participant Agent
    participant State as Agent State
    participant Ido as Ido Server
    participant Human as Human (Web UI)

    User->>Agent: task prompt
    Agent->>Ido: ido_send_task (surface_type=notification, severity=info|warning|error)
    Ido-->>Agent: task_id · COMPLETED
    Agent->>State: record notification sent
    note over Human: receives notification
    Agent-->>User: continues immediately
```

**Run:** `python examples/{framework}/5_notification.py`

---

## See Also

- [`examples/`](../examples/) — runnable code for every pattern × framework
- [`test.sh`](../test.sh) — `./test.sh park`, `./test.sh notify`, `./test.sh all`
- [`src/ido_client/adapters/`](../src/ido_client/adapters/) — framework adapter implementations
