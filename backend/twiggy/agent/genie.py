import json
import logging
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any, Literal
from uuid import UUID

from anyio.to_thread import run_sync

from twiggy.agent.consent import is_clear_yes
from twiggy.agent.conversations import TurnStart, save_messages, set_pending, start_turn
from twiggy.agent.llm import LLM, Message, TextDelta, ToolCall, Usage
from twiggy.agent.mcp_client import McpToolbox, ToolOutcome
from twiggy.agent.offers import offered_dishes
from twiggy.agent.stated_limits import stated_max_total
from twiggy.core.errors import DomainError
from twiggy.core.orders import SECOND_CONFIRMATION_ABOVE

MAX_TOOL_CALLS = 8
CHECKS_ALLERGENS = {"search_restaurants", "add_to_cart", "preview_order", "get_past_orders"}
FINDS_DISHES = {"search_restaurants", "get_menu", "get_past_orders"}
RETURNS_CART = {"add_to_cart", "update_cart_item", "view_cart"}
CHANGES_CART = {"add_to_cart", "update_cart_item"}
NEEDS_NEW_PREVIEW = {"CART_CHANGED", "CONFIRMATION_EXPIRED"}

NEEDS_USER_YES = ToolOutcome(
    json.dumps(
        {
            "ok": False,
            "error": {
                "code": "NEEDS_USER_YES",
                "message": "Only the user's yes to a preview places an order. Call preview_order.",
            },
        }
    ),
    data=None,
    is_error=True,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ChatEvent:
    type: Literal[
        "conversation",
        "token",
        "tool_start",
        "tool_end",
        "options",
        "cart",
        "preview",
        "order",
        "confirm_again",
        "error",
        "done",
    ]
    data: dict[str, Any]

    def encode(self) -> str:
        return f"event: {self.type}\ndata: {json.dumps(self.data, ensure_ascii=False)}\n\n"


class Genie:
    def __init__(self, llm: LLM):
        self.llm = llm

    async def run_turn(
        self, conversation_id: UUID, text: str, mcp_url: str
    ) -> AsyncIterator[ChatEvent]:
        yield ChatEvent("conversation", {"id": str(conversation_id)})
        started = time.perf_counter()
        stats = TurnStats()
        try:
            start = await run_sync(start_turn, conversation_id, text)
            async with McpToolbox.connect(mcp_url, start.agent_token) as toolbox:
                turn = Turn(self.llm, toolbox, conversation_id, text, start, stats)
                async for event in turn.run():
                    yield event
        except Exception:
            logger.exception("A chat turn failed")
            message = "Something went wrong. Your cart is safe; please try again."
            yield ChatEvent("error", {"code": "GENIE_FAILED", "message": message})
        yield ChatEvent("done", stats.summary(time.perf_counter() - started))


@dataclass
class TurnStats:
    tool_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    models: list[str] = field(default_factory=list)

    def add(self, usage: Usage) -> None:
        self.input_tokens += usage.input_tokens
        self.output_tokens += usage.output_tokens
        self.models.append(f"{usage.provider}:{usage.model}")

    def summary(self, seconds: float) -> dict[str, Any]:
        return {
            "tool_calls": self.tool_calls,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "models": self.models,
            "seconds": round(seconds, 2),
        }


class Turn:
    """One user message and everything Genie does to answer it."""

    def __init__(
        self,
        llm: LLM,
        toolbox: McpToolbox,
        conversation_id: UUID,
        text: str,
        start: TurnStart,
        stats: TurnStats,
    ):
        self._llm = llm
        self._toolbox = toolbox
        self._conversation_id = conversation_id
        self._text = text
        self._start = start
        self._stats = stats
        self._messages = start.context
        self._max_total = stated_max_total(text)
        self._preview: dict[str, Any] | None = None
        self._found: list[dict[str, Any]] = []
        self._changed_cart = False
        self._outcome = NEEDS_USER_YES
        # The model is never offered the tool that places orders.
        self._tools = [tool for tool in toolbox.tools if tool["function"]["name"] != "place_order"]

    async def run(self) -> AsyncIterator[ChatEvent]:
        pending = self._start.pending_confirmation_id
        try:
            if pending and is_clear_yes(self._text):
                async for event in self._place(pending):
                    yield event
            else:
                async for event in self._converse():
                    yield event
        except DomainError as error:
            if self._preview:
                async for event in self._say(_describe(self._preview["cart"])):
                    yield event
            else:
                yield ChatEvent("error", {"code": error.code, "message": error.message})
        if self._preview:
            await run_sync(set_pending, self._conversation_id, self._preview["confirmation_id"])
            # Not saved, or the model would copy it into its own replies.
            yield ChatEvent("token", {"text": _ask_for_yes(self._preview["cart"])})

    async def _place(self, confirmation_id: str) -> AsyncIterator[ChatEvent]:
        """The only way Genie places an order: the user's own yes to the last preview."""
        async for event in self._use_tool("place_order", {"confirmation_id": confirmation_id}):
            yield event
        result = self._outcome.data
        if result is None:
            async for event in self._explain_failed_order(self._outcome):
                yield event
        elif order := result["order"]:
            reply = (
                f"Done! Your order from {order['restaurant_name']} is placed: ₹{order['total']:,}, "
                f"arriving in about {order['eta_minutes']} minutes."
            )
            async for event in self._say(reply):
                yield event
        else:
            confirmation_id = result["confirmation_id"]
            await run_sync(set_pending, self._conversation_id, confirmation_id)
            yield ChatEvent("confirm_again", {"confirmation_id": confirmation_id})
            reply = (
                f"This order is above ₹{SECOND_CONFIRMATION_ABOVE:,}, so I need one more **yes** "
                "before I place it."
            )
            async for event in self._say(reply):
                yield event

    async def _explain_failed_order(self, outcome: ToolOutcome) -> AsyncIterator[ChatEvent]:
        error = json.loads(outcome.text)["error"]
        if error["code"] in NEEDS_NEW_PREVIEW:
            async for event in self._use_tool("preview_order", {}):
                yield event
        async for event in self._say(f"I haven't placed the order. {error['message']}"):
            yield event

    async def _converse(self) -> AsyncIterator[ChatEvent]:
        if self._start.over_message_limit:
            raise DomainError(
                "CHAT_LIMIT_REACHED", "Genie has reached today's message limit. Try again tomorrow."
            )
        while True:
            text = ""
            calls: list[ToolCall] = []
            async for part in self._llm.stream(self._messages, self._tools):
                match part:
                    case TextDelta():
                        text += part.text
                        yield ChatEvent("token", {"text": part.text})
                    case ToolCall():
                        calls.append(part)
                    case Usage():
                        self._stats.add(part)

            if not calls:
                if text:
                    await self._remember({"role": "assistant", "content": text})
                    if options := self._options_in(text):
                        yield options
                elif not self._preview:
                    async for event in self._say("Sorry, I missed that. What would you like?"):
                        yield event
                return
            if self._stats.tool_calls + len(calls) > MAX_TOOL_CALLS:
                async for event in self._say(
                    "That took more steps than I can do at once. What should I do next?"
                ):
                    yield event
                return
            async for event in self._answer_calls(text, calls):
                yield event

    async def _answer_calls(self, text: str, calls: list[ToolCall]) -> AsyncIterator[ChatEvent]:
        requests = [call.as_message() for call in calls]
        exchange: list[Message] = [
            {"role": "assistant", "content": text or None, "tool_calls": requests}
        ]
        for call in calls:
            async for event in self._use_tool(call.name, call.arguments):
                yield event
            exchange.append(
                {"role": "tool", "tool_call_id": call.id, "content": self._outcome.text}
            )
        await self._remember(*exchange)

    async def _use_tool(self, name: str, arguments: dict[str, Any]) -> AsyncIterator[ChatEvent]:
        """Run one tool, leaving its result in self._outcome."""
        arguments = self._with_stated_limits(name, arguments)
        self._stats.tool_calls += 1
        yield ChatEvent("tool_start", {"name": name, "arguments": arguments})
        started = time.perf_counter()
        is_users_yes = arguments.get("confirmation_id") == self._start.pending_confirmation_id
        if name == "place_order" and not (is_users_yes and is_clear_yes(self._text)):
            self._outcome = NEEDS_USER_YES
        else:
            self._outcome = await self._toolbox.call(name, arguments)
        yield ChatEvent(
            "tool_end",
            {
                "name": name,
                "is_error": self._outcome.is_error,
                "result": self._outcome.text,
                "seconds": round(time.perf_counter() - started, 2),
            },
        )
        if result := self._outcome.data:
            for event in self._events_for(name, result):
                yield event

    def _with_stated_limits(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Apply limits from the user's own words, whatever the model passed."""
        limited = dict(arguments)
        if name in CHECKS_ALLERGENS and self._start.avoid_allergens:
            given = arguments.get("avoid_allergens") or []
            limited["avoid_allergens"] = list({*given, *self._start.avoid_allergens})
        if name == "preview_order" and self._max_total is not None:
            limited["max_total"] = min(
                arguments.get("max_total") or self._max_total, self._max_total
            )
        return limited

    def _events_for(self, name: str, result: dict[str, Any]) -> list[ChatEvent]:
        if name in FINDS_DISHES:
            self._found.append(result)
        if name in CHANGES_CART:
            self._preview = None
            self._changed_cart = True
        if name in RETURNS_CART:
            return [ChatEvent("cart", result)]
        if name == "preview_order":
            self._preview = result
            return [ChatEvent("cart", result["cart"]), ChatEvent("preview", result)]
        if name == "place_order" and result["order"]:
            return [ChatEvent("order", result["order"])]
        return []

    def _options_in(self, reply: str) -> ChatEvent | None:
        """Dishes to choose from, unless Genie already chose one."""
        dishes = [] if self._changed_cart or self._preview else offered_dishes(self._found, reply)
        return (
            ChatEvent("options", {"dishes": [d.model_dump() for d in dishes]}) if dishes else None
        )

    async def _say(self, text: str) -> AsyncIterator[ChatEvent]:
        yield ChatEvent("token", {"text": text})
        await self._remember({"role": "assistant", "content": text.strip()})

    async def _remember(self, *messages: Message) -> None:
        """Saved as they happen, so a closed browser or a crash loses nothing."""
        self._messages.extend(messages)
        await run_sync(save_messages, self._conversation_id, list(messages))


def _describe(cart: dict[str, Any]) -> str:
    items = ", ".join(f"{item['quantity']} {item['name']}" for item in cart["items"])
    return f"{items} from {cart['restaurant']['name']}, in about {cart['eta_minutes']} minutes."


def _ask_for_yes(cart: dict[str, Any]) -> str:
    """Written by code, so the user always sees the warnings and that nothing is ordered."""
    warnings = "".join(f"\n\nPlease note: {warning}." for warning in cart["warnings"])
    return (
        f"{warnings}\n\nNothing is ordered yet. Reply **yes** to place this order for "
        f"₹{cart['total']:,}, or tell me what to change."
    )
