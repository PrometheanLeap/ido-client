"""PydanticAI adapter for Ido tools.

Connects to the Ido MCP server via PydanticAI's native ``MCPToolset``.
PydanticAI auto-discovers all Ido tools with proper schemas.

Prerequisites::

    pip install ido-client[pydanticai]

Usage::

    from pydantic_ai import Agent
    from pydantic_ai.models.openai import OpenAIChatModel
    from pydantic_ai.providers.openai import OpenAIProvider
    from ido_client.adapters.pydanticai import create_toolset

    toolset = create_toolset(base_url="http://localhost:8645", api_key="ido_k_...")

    model = OpenAIChatModel(
        model_name="gpt-4o",
        provider=OpenAIProvider(base_url="https://api.openai.com/v1", api_key="sk-..."),
    )
    agent = Agent(
        model=model,
        toolsets=[toolset],
        system_prompt="Help the user via Ido tools.",
    )
"""

from __future__ import annotations

from pydantic_ai.mcp import MCPToolset, StreamableHttpTransport  # type: ignore[import-not-found]
from ido_client.config import IDO_API_KEY_HEADER


def create_toolset(base_url: str, api_key: str) -> MCPToolset:
    """Connect to the Ido MCP server and return a PydanticAI ``MCPToolset``.

    PydanticAI handles tool schema discovery automatically via the MCP
    protocol — no manual wrapping, no schema building.
    """
    return MCPToolset(
        client=StreamableHttpTransport(
            url=f"{base_url}/api/v1/mcp",
            headers={IDO_API_KEY_HEADER: api_key},
        ),
    )
