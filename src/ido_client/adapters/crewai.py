"""CrewAI adapter for Ido tools.

Connects to the Ido MCP server via the MCP Python SDK and wraps each
tool as a CrewAI ``BaseTool``. CrewAI tools are synchronous, so this
adapter manages a short-lived MCP session per tool call.

Prerequisites::

    pip install ido-client[crewai]

Usage::

    from ido_client.adapters.crewai import create_tools

    tools = await create_tools(base_url="http://localhost:8645", api_key="ido_k_...")
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

import httpx
from mcp import ClientSession  # type: ignore[import-not-found]
from mcp.client.streamable_http import streamable_http_client  # type: ignore[import-not-found]
from pydantic import BaseModel, Field, create_model
from ido_client.config import IDO_API_KEY_HEADER


def _call_mcp_tool(url: str, headers: dict, tool_name: str, arguments: dict) -> Any:
    """Call one Ido MCP tool synchronously from a CrewAI (sync) context.

    Opens a fresh MCP session per call — simple and event-loop safe.
    """
    async def _run() -> Any:
        async with httpx.AsyncClient(headers=headers) as http_client:
            async with streamable_http_client(url, http_client=http_client) as (read, write, _):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.call_tool(tool_name, arguments=arguments)
                    if result.content:
                        text = result.content[0].text
                        try:
                            return json.loads(text)
                        except (json.JSONDecodeError, AttributeError):
                            return text
                    return {}

    return asyncio.run(_run())


def _build_args_schema(tool_schema: dict[str, Any]) -> type[BaseModel]:
    """Build a Pydantic model from a JSON Schema for CrewAI tool input."""
    properties = tool_schema.get("properties", {})
    required = set(tool_schema.get("required", []))
    fields: dict[str, Any] = {}
    for field_name, prop in properties.items():
        field_type: type = str
        if prop.get("type") == "object":
            field_type = dict
        elif prop.get("type") == "array":
            field_type = list
        elif prop.get("type") == "number":
            field_type = float
        desc = prop.get("description", "")
        if field_name in required:
            fields[field_name] = (field_type, Field(..., description=desc))
        else:
            fields[field_name] = (field_type | None, Field(default=None, description=desc))
    return create_model("Input", **fields)


async def create_tools(base_url: str, api_key: str) -> list[Any]:
    """Connect to the Ido MCP server, discover all tools, and return CrewAI wrappers.

    Each tool opens its own short-lived MCP session when called, keeping
    the sync/async boundary clean.
    """
    from crewai.tools import BaseTool  # type: ignore[import-not-found]

    url = f"{base_url}/api/v1/mcp"
    headers = {IDO_API_KEY_HEADER: api_key}

    # Discover tools via MCP
    async with httpx.AsyncClient(headers=headers) as http_client:
        async with streamable_http_client(url, http_client=http_client) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                mcp_tools = (await session.list_tools()).tools

    tools = []
    for mcp_tool in mcp_tools:
        name = mcp_tool.name
        description = mcp_tool.description or name
        schema = mcp_tool.inputSchema or {}
        _url, _headers = url, headers  # capture for closure

        tool_cls = type(
            f"Ido{name.replace('ido_', '').replace('_', ' ').title().replace(' ', '')}Tool",
            (BaseTool,),
            {
                "__module__": __name__,
                "_run": lambda self, _n=name, **kw: json.dumps(
                    _call_mcp_tool(_url, _headers, _n, {k: v for k, v in kw.items() if v is not None})
                ),
            },
        )
        tools.append(tool_cls(
            name=name,
            description=description,
            args_schema=_build_args_schema(schema),
        ))
    return tools
