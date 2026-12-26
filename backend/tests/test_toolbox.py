import pytest

from twiggy.agent.mcp_client import McpToolbox
from twiggy.config import Settings
from twiggy.mcp_server.server import accepted_hosts

pytestmark = pytest.mark.anyio


async def test_genie_uses_the_real_mcp_server(live_server, eval_token):
    async with McpToolbox.connect(f"{live_server}/mcp", eval_token("veg")) as toolbox:
        tools = {tool["function"]["name"]: tool["function"] for tool in toolbox.tools}
        assert "dish_id" in tools["add_to_cart"]["parameters"]["properties"]
        assert tools["add_to_cart"]["description"]

        added = await toolbox.call("add_to_cart", {"dish_id": "D0001"})
        assert not added.is_error
        assert added.data and added.data["total"] == 343

        refused = await toolbox.call("add_to_cart", {"dish_id": "D0002"})
        assert refused.is_error
        assert "DIET_CONFLICT" in refused.text

        assert (await toolbox.call("no_such_tool", {})).is_error


def test_local_connections_work_whatever_the_public_address():
    hosts = accepted_hosts(Settings(allowed_hosts=["api.example.com"]))
    assert {"api.example.com", "127.0.0.1:*"} <= set(hosts)
