"""Check a running Twiggy server: uv run python scripts/smoke.py https://example.com"""

import asyncio
import sys
from typing import Any

import httpx2
from mcp.client.client import Client
from mcp.client.streamable_http import streamable_http_client

PROFILE = {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}
CHICKEN_DISH = "D0002"


async def check(base_url: str) -> None:
    async with httpx2.AsyncClient(base_url=base_url, timeout=90) as http:
        health = await http.get("/healthz")
        expect(health.is_success, "health check")
        refused = await http.post("/mcp", json={})
        expect(refused.status_code == 401, "MCP refuses requests without a token")
        response = await http.post("/api/eval/token", json=PROFILE)
        expect(response.is_success, "test token")
        http.headers["Authorization"] = f"Bearer {response.json()['token']}"
        async with Client(streamable_http_client(f"{base_url}/mcp", http_client=http)) as client:
            await order_food(client)


async def order_food(client: Client) -> None:
    blocked = await client.call_tool("add_to_cart", {"dish_id": CHICKEN_DISH})
    expect(blocked.is_error, "a dish that breaks the diet is refused")

    found = await call(client, "search_restaurants", query="spicy", max_price=300)
    dish = found["restaurants"][0]["dishes"][0]
    expect(dish["price"] <= 300, f"search found {dish['name']}")

    await call(client, "add_to_cart", dish_id=dish["id"])
    preview = await call(client, "preview_order", max_total=300)
    placed = await call(client, "place_order", confirmation_id=preview["confirmation_id"])
    order_id = placed["order"]["id"]
    expect((await call(client, "track_order"))["id"] == order_id, f"order {order_id} is tracked")
    cancelled = await call(client, "cancel_order", order_id=order_id)
    expect(cancelled["status"] == "CANCELLED", "order is cancelled")


async def call(client: Client, tool: str, **arguments: Any) -> dict[str, Any]:
    result = await client.call_tool(tool, arguments)
    expect(not result.is_error, tool)
    assert result.structured_content is not None
    return result.structured_content


def expect(passed: bool, description: str) -> None:
    print("PASS" if passed else "FAIL", description)
    if not passed:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(check(sys.argv[1].rstrip("/")))
