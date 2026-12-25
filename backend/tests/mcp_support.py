import json
from contextlib import asynccontextmanager

import httpx2
from mcp.client.client import Client
from mcp.client.streamable_http import streamable_http_client


@asynccontextmanager
async def connect(url, token):
    async with (
        httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}) as http,
        Client(streamable_http_client(url, http_client=http)) as client,
    ):
        yield McpUser(client)


class McpUser:
    def __init__(self, client):
        self.client = client

    async def call(self, tool, **arguments):
        """Call a tool that should succeed and return its structured output."""
        result = await self.client.call_tool(tool, arguments)
        assert not result.is_error, result.content
        return result.structured_content

    async def refusal(self, tool, **arguments):
        """Call a tool that should be refused and return the error code."""
        result = await self.client.call_tool(tool, arguments)
        assert result.is_error, result.content
        body = json.loads(result.content[0].text)
        assert body["ok"] is False
        return body["error"]["code"]

    async def text(self, tool, **arguments):
        result = await self.client.call_tool(tool, arguments)
        return result.model_dump_json()
