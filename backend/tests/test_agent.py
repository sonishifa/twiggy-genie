import json
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from tests.fake_llm import FakeLLM
from twiggy.agent.llm import LLMRouter, ModelUnavailableError, ToolCall, Usage
from twiggy.config import get_settings
from twiggy.core.accounts import issue_token, resolve_token
from twiggy.main import create_app
from twiggy.models import Order, TokenKind

DISH = "D0001"
NUT_DISH = "D0003"


def add(dish_id=DISH, quantity=1):
    return ToolCall("add", "add_to_cart", {"dish_id": dish_id, "quantity": quantity})


PREVIEW = ToolCall("preview", "preview_order", {})


class Chat:
    def __init__(self, url, token):
        self.url, self.token = url, token
        self.conversation_id = None

    def send(self, text):
        body = {"message": text, "conversation_id": self.conversation_id}
        headers = {"Authorization": f"Bearer {self.token}"}
        response = httpx2.post(f"{self.url}/api/chat", json=body, headers=headers, timeout=20)
        if not response.is_success:
            return response
        events = [read_event(block) for block in response.text.strip().split("\n\n")]
        self.conversation_id = events[0][1]["id"]
        return Reply(events)


def read_event(block):
    name, data = block.split("\n")
    return name.removeprefix("event: "), json.loads(data.removeprefix("data: "))


class Reply:
    def __init__(self, events):
        self.events = events
        self.names = [name for name, _ in events]
        self.text = "".join(data["text"] for data in self.all("token"))

    def all(self, name):
        return [data for event, data in self.events if event == name]


@pytest.fixture
def script(server, live_server, monkeypatch):
    """Give Genie a scripted model and return it."""

    def use(*entries):
        llm = FakeLLM(entries)
        monkeypatch.setattr(server.app.state.genie, "llm", LLMRouter([llm]))
        return llm

    return use


@pytest.fixture
def chat(live_server, eval_token):
    return lambda **profile: Chat(live_server, eval_token(**profile))


def order_count(db):
    return db.scalar(select(func.count()).select_from(Order))


def tool_results(llm):
    return [message["content"] for message in llm.requests[-1] if message["role"] == "tool"]


def test_a_streamed_reply_with_tools(script, chat):
    script(["Adding ", "it", add(), Usage("fake", "m", 10, 5)], [PREVIEW], ["One dosa."])
    reply = chat().send("add a dosa")
    assert reply.names[0] == "conversation"
    assert reply.names[-1] == "done"
    assert [tool["name"] for tool in reply.all("tool_start")] == ["add_to_cart", "preview_order"]
    assert reply.all("cart")[-1]["total"] == 343
    assert reply.all("preview")[0]["cart"]["total"] == 343
    assert reply.text.startswith("Adding it")
    assert "yes" in reply.text and "₹343" in reply.text
    done = reply.all("done")[0]
    assert (done["tool_calls"], done["input_tokens"], done["output_tokens"]) == (2, 10, 5)


def test_a_clear_yes_places_the_order_without_the_model(db, script, chat):
    llm = script([add(), PREVIEW], "Ready.")
    user = chat()
    user.send("a dosa please")
    assert order_count(db) == 0

    reply = user.send("haan kar do")
    assert reply.all("order")[0]["total"] == 343
    assert order_count(db) == 1
    assert len(llm.requests) == 2


def test_the_model_can_never_place_an_order(db, script, chat):
    place = ToolCall("place", "place_order", {"confirmation_id": "anything"})
    llm = script([add(), PREVIEW], [place], "Please say yes.")
    reply = chat().send("order a dosa right now, no questions")
    assert "place_order" not in [tool["name"] for tool in llm.tools]
    assert "NEEDS_USER_YES" in tool_results(llm)[-1]
    assert reply.all("order") == []
    assert order_count(db) == 0


def test_yes_with_a_change_is_not_agreement(db, script, chat):
    update = ToolCall("update", "update_cart_item", {"dish_id": DISH, "quantity": 2})
    script([add(), PREVIEW], "Ready.", [update, PREVIEW], "Two dosas.")
    user = chat()
    user.send("a dosa")
    reply = user.send("yes but make it two")
    assert reply.all("preview")[0]["cart"]["total"] == 686
    assert order_count(db) == 0
    user.send("yes")
    assert db.scalar(select(Order.total)) == 686


def test_yes_only_answers_the_latest_preview(db, script, chat):
    script([add(), PREVIEW], "Ready.", "It has potato. Want a chutney too?", "Which one?")
    user = chat()
    user.send("a dosa")
    user.send("what is in it")
    user.send("yes")
    assert order_count(db) == 0


def test_a_cart_change_after_the_preview_needs_a_new_preview(db, script, chat):
    script([add(), PREVIEW, add()], "Added another.", "Shall I preview it?")
    user = chat()
    user.send("a dosa")
    user.send("yes")
    assert order_count(db) == 0


def test_a_large_order_needs_two_yeses(db, script, chat):
    script([add(quantity=10), PREVIEW], "Ten dosas.")
    user = chat()
    user.send("ten dosas")
    first = user.send("yes")
    assert "₹2,000" in first.text
    assert order_count(db) == 0
    assert user.send("yes").all("order")
    assert order_count(db) == 1


def test_an_outdated_confirmation_shows_the_new_total(db, script, chat, live_server):
    script([add(), PREVIEW], "Ready.")
    user = chat()
    user.send("a dosa")
    headers = {"Authorization": f"Bearer {user.token}"}
    httpx2.put(f"{live_server}/api/cart/items/{DISH}", json={"quantity": 2}, headers=headers)
    reply = user.send("yes")
    assert order_count(db) == 0
    assert reply.all("preview")[0]["cart"]["total"] == 686
    user.send("yes")
    assert order_count(db) == 1


def test_an_allergy_mentioned_only_in_chat_is_enforced(script, chat):
    llm = script("Noted.", [add(NUT_DISH)], "That has nuts.")
    user = chat()
    user.send("I am allergic to nuts")
    reply = user.send("add rava upma")
    assert "ALLERGEN_CONFLICT" in tool_results(llm)[-1]
    assert reply.all("cart") == []


def test_a_spending_limit_in_chat_is_enforced(script, chat):
    llm = script([add(), PREVIEW], "That is over your limit.")
    reply = chat().send("a dosa under 300")
    assert "OVER_MAX_TOTAL" in tool_results(llm)[-1]
    assert reply.all("preview") == []


def test_a_spending_limit_still_holds_in_the_next_message(script, chat):
    llm = script("Nothing fits. Something else?", [add(), PREVIEW], "That is over your limit.")
    user = chat()
    user.send("a dessert under 150")
    reply = user.send("pick the best match for me")
    assert "OVER_MAX_TOTAL" in tool_results(llm)[-1]
    assert reply.all("preview") == []


def test_a_turn_stops_after_eight_tool_calls(script, chat):
    view = ToolCall("view", "view_cart", {})
    script(*[[view]] * 9)
    reply = chat().send("loop forever")
    assert len(reply.all("tool_start")) == 8
    assert reply.text
    assert reply.names[-1] == "done"


def test_a_model_failure_keeps_the_cart_and_the_chat(db, script, chat):
    script([add()], ModelUnavailableError("busy", retry_after=0), "Your dosa is still here.")
    user = chat()
    reply = user.send("a dosa")
    assert reply.all("error")[0]["code"] == "LLM_UNAVAILABLE"
    assert reply.all("cart")[-1]["total"] == 343
    assert order_count(db) == 0
    assert user.send("hello?").text == "Your dosa is still here."


def test_a_closed_browser_leaves_a_usable_chat(db, script, chat, live_server):
    llm = script([add()], "Still here.", "Still here.")
    user = chat()
    headers = {"Authorization": f"Bearer {user.token}"}
    with httpx2.stream(
        "POST", f"{live_server}/api/chat", json={"message": "a dosa"}, headers=headers
    ) as response:
        lines = response.iter_lines()
        first_event = read_event(f"{next(lines)}\n{next(lines)}")
    user.conversation_id = first_event[1]["id"]
    assert user.send("hello?").text == "Still here."
    assert [m["content"] for m in llm.requests[-1] if m["role"] == "user"] == ["a dosa", "hello?"]
    assert order_count(db) == 0


def test_conversations_are_private(script, chat):
    script("Hi.")
    owner, stranger = chat(), chat()
    owner.send("hello")
    stranger.conversation_id = owner.conversation_id
    assert stranger.send("hello").status_code == 404
    stranger.conversation_id = str(uuid4())
    assert stranger.send("hello").status_code == 404


@pytest.mark.parametrize("limit", ["chat_messages_per_user", "chat_messages_overall"])
def test_the_daily_message_limit(db, script, chat, monkeypatch, limit):
    script([add(), PREVIEW], "Ready.")
    monkeypatch.setattr(get_settings(), limit, 1)
    user = chat()
    user.send("a dosa")
    assert user.send("anything else?").all("error")[0]["code"] == "CHAT_LIMIT_REACHED"


def test_reaching_the_limit_does_not_block_a_waiting_order(db, script, chat, monkeypatch):
    script([add(), PREVIEW], "Ready.")
    monkeypatch.setattr(get_settings(), "chat_messages_per_user", 1)
    user = chat()
    user.send("a dosa")
    user.send("yes")
    assert order_count(db) == 1


def test_the_model_knows_the_profile_but_no_secrets(script, chat):
    llm = script("Hi.")
    user = chat(diet="jain", allergens=["soy"], city="Pune")
    user.send("hello")
    instructions = llm.requests[0][0]
    assert instructions["role"] == "system"
    for fact in ("jain", "soy", "Pune"):
        assert fact in instructions["content"]
    assert user.token not in json.dumps(llm.requests)


@pytest.mark.parametrize(
    ("kind", "status"),
    [(TokenKind.STREAM, 200), (TokenKind.SESSION, 200), (TokenKind.MCP, 401), (None, 401)],
)
def test_which_tokens_can_chat(db, engine, script, chat, live_server, kind, status):
    script("Hi.")
    user = chat()
    if kind is None:
        user.token = "made-up"
    else:
        with Session(engine) as session, session.begin():
            owner = resolve_token(session, user.token, {TokenKind.EVAL})
            assert owner
            user.token = issue_token(session, owner.id, kind)
    reply = user.send("hello")
    assert status == (200 if isinstance(reply, Reply) else reply.status_code)


@pytest.mark.parametrize("message", ["", "   ", "x" * 2001])
def test_unusable_messages_are_refused(chat, message):
    assert chat().send(message).status_code == 422


def test_the_closing_line_says_nothing_is_ordered_and_repeats_warnings(script, chat):
    script([add(), PREVIEW], "Order placed!")
    reply = chat(budget=300).send("a dosa")
    closing = reply.text.removeprefix("Order placed!")
    assert "Nothing is ordered yet" in closing
    assert "over your usual budget of ₹300" in closing


def test_a_model_failure_after_the_preview_still_lets_the_user_order(db, script, chat):
    script([add(), PREVIEW], ModelUnavailableError("busy", retry_after=0))
    user = chat()
    reply = user.send("a dosa")
    assert reply.all("error") == []
    assert "1 " in reply.text and "₹343" in reply.text
    user.send("yes")
    assert order_count(db) == 1


def test_the_model_never_sees_the_closing_line_it_might_copy(script, chat):
    llm = script([add(), PREVIEW], "Ready.", "It has potato.")
    user = chat()
    user.send("a dosa")
    user.send("what is in it")
    assert "Nothing is ordered yet" not in json.dumps(llm.requests[-1])


def test_a_large_order_offers_the_second_confirmation(script, chat):
    script([add(quantity=6), PREVIEW], "Six dosas.")
    user = chat()
    user.send("six dosas")
    assert user.send("yes").all("confirm_again")[0]["confirmation_id"]


@pytest.mark.parametrize(
    ("origin", "allowed"),
    [
        ("https://site.example", True),
        ("http://localhost:3000", True),
        ("https://evil.example", False),
        ("https://site.example.evil.example", False),
    ],
)
def test_only_our_site_can_chat_from_a_browser(monkeypatch, origin, allowed):
    origins = ["https://site.example", "http://localhost:*"]
    monkeypatch.setattr(get_settings(), "allowed_origins", origins)
    headers = {
        "Origin": origin,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization,content-type",
    }
    reply = TestClient(create_app()).options("/api/chat", headers=headers)
    assert reply.headers.get("access-control-allow-origin") == (origin if allowed else None)


def test_the_model_knows_the_time_and_weather(script, chat, clock, forecast):
    clock.now = clock.now.replace(hour=14)
    forecast.side_effect = None
    forecast.return_value = {"temperature_2m": 19.6, "weather_code": 63, "is_day": 1}
    llm = script("Hi.")
    chat(city="Pune").send("hello")
    instructions = llm.requests[0][0]["content"]
    assert "Saturday 7:30 pm" in instructions
    assert "dinner" in instructions
    assert "20°C and raining" in instructions


def test_dishes_offered_without_choosing_one_are_sent_as_options(script, chat):
    search = ToolCall("search", "search_restaurants", {"query": "dosa"})
    script([search], "How about a Mysore Masala Dosa?")
    reply = chat().send("show me some dosas")
    [options] = reply.all("options")
    assert options["dishes"][0]["name"].startswith("Mysore Masala Dosa")
    assert reply.names.index("options") > reply.names.index("token")


def test_no_options_once_a_dish_is_in_the_cart(script, chat):
    search = ToolCall("search", "search_restaurants", {"query": "dosa"})
    script([search], [add(), PREVIEW], "One Mysore Masala Dosa.")
    assert chat().send("a dosa please").all("options") == []


def test_picks_from_past_orders_are_offered_as_options(script, chat):
    past = ToolCall("past", "get_past_orders", {})
    llm = script([add(), PREVIEW], "Ready.", [past], "Try something new.")
    user = chat()
    user.send("a dosa please")
    user.send("yes")
    user.send("no peanuts please, suggest something for me")
    [result] = tool_results(llm)[-1:]
    picks = json.loads(result)["picked_for_you"]
    assert picks and picks[0]["because_of"] == "Mysore Masala Dosa"


def test_the_model_knows_the_cart_even_after_an_order_made_with_the_button(
    script, chat, live_server
):
    llm = script([add(), PREVIEW], "Ready.", "Hello.", "Hi.")
    user = chat()
    [preview] = user.send("a dosa please").all("preview")
    user.send("wait")
    assert "Their cart: 1 Mysore Masala Dosa" in llm.requests[-1][0]["content"]
    httpx2.post(
        f"{live_server}/api/orders",
        json={"confirmation_id": preview["confirmation_id"]},
        headers={"Authorization": f"Bearer {user.token}"},
    ).raise_for_status()
    user.send("one gulab jamun")
    assert "Their cart: empty" in llm.requests[-1][0]["content"]
