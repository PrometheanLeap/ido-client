"""Framework adapters for the Ido tool.

Each adapter exposes Ido tools in the target framework's native format.
The LLM sees the same tool surface as Ido's MCP server.

Adapters
--------
- :mod:`ido_client.adapters.adk`        — Google ADK via ``McpToolset``
- :mod:`ido_client.adapters.autogen`    — AutoGen ``FunctionTool``
- :mod:`ido_client.adapters.crewai`     — CrewAI ``BaseTool``
- :mod:`ido_client.adapters.langchain`  — LangChain ``StructuredTool``
- :mod:`ido_client.adapters.pydanticai` — PydanticAI ``MCPToolset``
"""

from __future__ import annotations

from ido_client.tools import IdoTool, IdoToolConfig

__all__ = ["IdoTool", "IdoToolConfig"]
