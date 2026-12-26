from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Self

import httpx2
from mcp.client.client import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.types import TextContent


@dataclass(frozen=True)
class ToolOutcome:
    text: str
    data: dict[str, Any] | None
    is_error: bool


class McpToolbox:
    """Twiggy's MCP tools, used by Genie exactly as an outside assistant would."""

    def __init__(self, client: Client, tools: list[dict[str, Any]]):
        self._client = client
        self.tools = tools

    @classmethod
    @asynccontextmanager
    async def connect(cls, url: str, token: str) -> AsyncIterator[Self]:
        headers = {"Authorization": f"Bearer {token}"}
        async with (
            httpx2.AsyncClient(headers=headers, timeout=30) as http,
            Client(streamable_http_client(url, http_client=http)) as client,
        ):
            listed = await client.list_tools()
            tools = [
                {
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.input_schema,
                    },
                }
                for tool in listed.tools
            ]
            yield cls(client, tools)

    async def call(self, name: str, arguments: dict[str, Any]) -> ToolOutcome:
        result = await self._client.call_tool(name, arguments)
        text = "".join(part.text for part in result.content if isinstance(part, TextContent))
        return ToolOutcome(text, result.structured_content, bool(result.is_error))
