"""AutoGen adapter for Ido tools.

Connects to the Ido MCP server via AutoGen's native MCP tool discovery.
AutoGen discovers all 8 Ido tools with proper schemas — no manual wrapping.

Prerequisites::

    pip install ido-client[autogen]

Usage::

    from ido_client.adapters.autogen import create_tools

    tools = await create_tools(base_url="http://localhost:8645", api_key="ido_k_...")

    agent = AssistantAgent(
        name="assistant",
        model_client=...,
        tools=tools,
        system_message="Help the user via Ido tools.",
    )
"""

from __future__ import annotations

from autogen_ext.tools.mcp import (  # type: ignore[import-not-found]
    StreamableHttpServerParams,
    mcp_server_tools,
)
from ido_client.config import IDO_API_KEY_HEADER


async def create_tools(base_url: str, api_key: str) -> list:
    """Connect to the Ido MCP server and discover all tools.

    AutoGen handles tool schema discovery automatically via the MCP protocol
    — no manual wrapping, no ``exec``, no schema building.
    """
    return await mcp_server_tools(
        StreamableHttpServerParams(
            url=f"{base_url}/api/v1/mcp",
            headers={IDO_API_KEY_HEADER: api_key},
        ),
    )
