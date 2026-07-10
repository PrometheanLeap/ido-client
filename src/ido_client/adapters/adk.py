"""Google ADK adapter for Ido tools.

Connects to the Ido MCP server via ADK's native ``McpToolset``.  ADK
auto-discovers all 8 Ido tools with proper schemas — no manual wrapping.

Prerequisites::

    pip install ido-client[adk]

Usage::

    from ido_client.adapters.adk import create_toolset

    toolset = create_toolset(base_url="http://localhost:8645", api_key="ido_k_...")

    agent = Agent(
        name="ido_agent",
        model=...,
        instruction="Help the user via Ido tools.",
        tools=[toolset],
    )
"""

from __future__ import annotations

from google.adk.tools.mcp_tool import McpToolset  # type: ignore[import-not-found]
from google.adk.tools.mcp_tool.mcp_session_manager import (  # type: ignore[import-not-found]
    StreamableHTTPConnectionParams,
)
from ido_client.config import IDO_API_KEY_HEADER


def create_toolset(base_url: str, api_key: str) -> McpToolset:
    """Connect to the Ido MCP server and discover all tools.

    ADK handles tool schema discovery automatically via the MCP protocol
    — no manual wrapping, no ``exec``, no schema building.
    """
    return McpToolset(
        connection_params=StreamableHTTPConnectionParams(
            url=f"{base_url}/api/v1/mcp",
            headers={IDO_API_KEY_HEADER: api_key},
        ),
    )
