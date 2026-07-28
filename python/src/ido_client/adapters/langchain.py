"""LangChain adapter for Ido tools.

Connects to the Ido MCP server via LangChain's native MCP client.
LangChain auto-discovers all Ido tools with proper schemas.

Prerequisites::

    pip install ido-client[langchain]

Usage::

    from ido_client.adapters.langchain import create_tools

    async with create_tools(base_url="http://localhost:8645", api_key="ido_k_...") as tools:
        agent = create_react_agent(model=llm, tools=tools)
"""

from __future__ import annotations

from langchain_mcp_adapters.client import MultiServerMCPClient  # type: ignore[import-not-found]
from ido_client.config import IDO_API_KEY_HEADER


async def create_tools(base_url: str, api_key: str) -> list:
    """Connect to the Ido MCP server and return all discovered tools.

    LangChain handles tool schema discovery automatically via the MCP
    protocol — no manual wrapping, no schema building.
    """
    client = MultiServerMCPClient(
        connections={
            "ido": {
                "url": f"{base_url}/api/v1/mcp",
                "transport": "http",
                "headers": {IDO_API_KEY_HEADER: api_key},
            }
        }
    )
    return await client.get_tools()
