from uuid import uuid4

import httpx2
import pytest

from tests.mcp_support import connect

pytestmark = pytest.mark.anyio

TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "update_cart_item",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
    "get_past_orders",
}
INITIALIZE = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-06-18",
        "capabilities": {},
        "clientInfo": {"name": "test", "version": "1"},
    },
}
MCP_HEADERS = {"Accept": "application/json, text/event-stream"}


def initialize(url, **headers):
    return httpx2.post(f"{url}/mcp", json=INITIALIZE, headers=MCP_HEADERS | headers)


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer made-up"}])
def test_a_valid_token_is_required(live_server, headers):
    assert initialize(live_server, **headers).status_code == 401


def test_clients_using_the_older_protocol_can_connect(live_server, eval_token):
    response = initialize(live_server, Authorization=f"Bearer {eval_token()}")
    assert response.status_code == 200
    assert "Twiggy" in response.text


@pytest.mark.parametrize("headers", [{"Host": "evil.example"}, {"Origin": "https://evil.example"}])
def test_unknown_hosts_and_websites_are_refused(live_server, eval_token, headers):
    response = initialize(live_server, Authorization=f"Bearer {eval_token()}", **headers)
    assert response.status_code in {403, 421}


async def test_every_tool_describes_its_input_and_output(mcp_user):
    async with mcp_user() as user:
        tools = (await user.client.list_tools()).tools
    assert {tool.name for tool in tools} == TOOLS
    for tool in tools:
        assert tool.description
        assert tool.output_schema and tool.output_schema["properties"]
        for name, schema in tool.input_schema["properties"].items():
            assert schema.get("description"), f"{tool.name}.{name} has no description"


async def test_a_complete_order(mcp_user):
    async with mcp_user(diet="veg", allergens=["peanut"]) as user:
        found = await user.call(
            "search_restaurants", query="spicy", max_price=300, max_eta_minutes=30
        )
        dish = found["restaurants"][0]["dishes"][0]
        await user.call("add_to_cart", dish_id=dish["id"])
        cart = await user.call("update_cart_item", dish_id=dish["id"], quantity=2)
        assert cart == await user.call("view_cart")

        shown = await user.call("preview_order")
        assert shown["cart"]["total"] == dish["price"] * 2
        placed = await user.call("place_order", confirmation_id=shown["confirmation_id"])
        order_id = placed["order"]["id"]

        assert (await user.call("track_order"))["id"] == order_id
        assert (await user.call("cancel_order", order_id=order_id))["status"] == "CANCELLED"
        past = await user.call("get_past_orders")
        assert [order["id"] for order in past["orders"]] == [order_id]


async def test_the_menu_shows_what_is_blocked(mcp_user):
    async with mcp_user(diet="veg") as user:
        dishes = (await user.call("get_menu", restaurant_id="R001"))["dishes"]
    assert len(dishes) == 25
    assert not next(dish for dish in dishes if dish["id"] == "D0002")["allowed"]


async def test_wrong_argument_types_are_refused(mcp_user):
    async with mcp_user() as user:
        result = await user.client.call_tool(
            "add_to_cart", {"dish_id": "D0001", "quantity": "lots"}
        )
    assert result.is_error


async def test_an_assistant_cannot_order_before_the_diet_and_location_are_known(live_server):
    account = {"name": "Asha", "email": f"{uuid4()}@example.com", "password": "correct horse"}
    async with httpx2.AsyncClient(base_url=f"{live_server}/api") as http:
        for path, body in [("/auth/signup", account), ("/tokens/mcp", None)]:
            token = (await http.post(path, json=body)).json()["token"]
            http.headers["Authorization"] = f"Bearer {token}"
    async with connect(f"{live_server}/mcp", token) as user:
        assert await user.refusal("search_restaurants") == "PROFILE_INCOMPLETE"
