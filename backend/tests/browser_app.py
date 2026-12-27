"""The real app with a scripted Genie, for the website's browser tests."""

from twiggy.agent.llm import TextDelta, ToolCall
from twiggy.core import maps, weather
from twiggy.core.errors import DomainError
from twiggy.main import create_app


def add(quantity):
    return ToolCall("add", "add_to_cart", {"dish_id": "D0001", "quantity": quantity})


PREVIEW = ToolCall("preview", "preview_order", {})
SEARCH = ToolCall("search", "search_restaurants", {"query": "Mysore Masala Dosa", "limit": 10})
SCRIPTS = {
    "a dosa please": [add(1), PREVIEW, "One **dosa** for you."],
    "show me some dosas": [SEARCH, "How about a Mysore Masala Dosa from Chaat Hub 1?"],
    "Mysore Masala Dosa from Chaat Hub 1 for ₹343": [add(1), PREVIEW, "One **dosa** for you."],
    "six dosas": [add(6), PREVIEW, "Six dosas for you."],
    "show me code": ["<img src=x onerror=alert(1)> is just text."],
    "fail": [DomainError("LLM_UNAVAILABLE", "Genie is busy right now. Your cart is safe.")],
}


class ScriptedLLM:
    async def stream(self, messages, tools):
        last_user = max(i for i, message in enumerate(messages) if message["role"] == "user")
        replies = [m for m in messages[last_user:] if m["role"] == "assistant"]
        step = SCRIPTS[messages[last_user]["content"]][len(replies)]
        if isinstance(step, Exception):
            raise step
        if isinstance(step, ToolCall):
            yield step
        else:
            for word in step.split(" "):
                yield TextDelta(f"{word} ")


app = create_app()
app.state.genie.llm = ScriptedLLM()
maps._fetch_address = lambda point: {"address": {"road": "Church Street"}}
maps._fetch_route = lambda origin, destination: [
    list(origin),
    [origin[0], destination[1]],
    list(destination),
]
weather._fetch = lambda city: {"temperature_2m": 22, "weather_code": 61, "is_day": 1}
