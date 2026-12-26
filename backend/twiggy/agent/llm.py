import json
import logging
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Protocol

import httpx2
from anyio import sleep
from openai import APIError, APIStatusError, AsyncOpenAI

from twiggy.config import Settings
from twiggy.core import clock
from twiggy.core.errors import DomainError

BASE_URLS = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "groq": "https://api.groq.com/openai/v1",
    "openrouter": "https://openrouter.ai/api/v1",
}
RATE_LIMIT_REST = 60
OUTAGE_REST = 10
MISCONFIGURED_REST = 600
LONGEST_WAIT = 10
TIMEOUT = httpx2.Timeout(8, connect=5)
# Gemini signs its tool calls and accepts this value for calls made by other models.
UNSIGNED_CALL = {"google": {"thought_signature": "skip_thought_signature_validator"}}

logger = logging.getLogger(__name__)

Message = dict[str, Any]


@dataclass(frozen=True)
class TextDelta:
    text: str


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]
    extra_content: dict[str, Any] | None = None

    def as_message(self) -> Message:
        function = {"name": self.name, "arguments": json.dumps(self.arguments)}
        message: Message = {"id": self.id, "type": "function", "function": function}
        return message | ({"extra_content": self.extra_content} if self.extra_content else {})


@dataclass(frozen=True)
class Usage:
    provider: str
    model: str
    input_tokens: int
    output_tokens: int


LLMEvent = TextDelta | ToolCall | Usage


@dataclass(frozen=True)
class LLMTarget:
    provider: str
    model: str

    @classmethod
    def parse(cls, text: str) -> "LLMTarget":
        provider, _, model = text.partition(":")
        return cls(provider, model)

    def __str__(self) -> str:
        return f"{self.provider}:{self.model}"


class ModelUnavailableError(Exception):
    def __init__(self, reason: str, retry_after: float):
        super().__init__(reason)
        self.retry_after = retry_after


class LLM(Protocol):
    def stream(
        self, messages: Sequence[Message], tools: Sequence[Message]
    ) -> AsyncIterator[LLMEvent]: ...


class TargetedLLM(LLM, Protocol):
    target: LLMTarget


class ChatModel:
    """One model at one provider, reached through its OpenAI-compatible API."""

    def __init__(self, target: LLMTarget, api_key: str, http: httpx2.AsyncClient):
        self.target = target
        self._client = AsyncOpenAI(
            api_key=api_key, base_url=BASE_URLS[target.provider], http_client=http, max_retries=0
        )

    async def stream(
        self, messages: Sequence[Message], tools: Sequence[Message]
    ) -> AsyncIterator[LLMEvent]:
        request: dict[str, Any] = {
            "model": self.target.model,
            "messages": [self._adapt(message) for message in messages],
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if tools:
            request["tools"] = tools
        try:
            async for event in self._read(await self._client.chat.completions.create(**request)):
                yield event
        except (APIError, httpx2.HTTPError) as error:
            raise ModelUnavailableError(type(error).__name__, _rest_seconds(error)) from error

    async def _read(self, chunks: AsyncIterator[Any]) -> AsyncIterator[LLMEvent]:
        calls: dict[int, dict[str, Any]] = {}
        usage = None
        async for chunk in chunks:
            usage = chunk.usage or usage
            for choice in chunk.choices:
                if choice.delta.content:
                    yield TextDelta(choice.delta.content)
                for part in choice.delta.tool_calls or []:
                    _collect_call(calls, part)
        for call in calls.values():
            yield ToolCall(
                call["id"], call["name"], _parse_arguments(call["arguments"]), call["extra_content"]
            )
        if usage:
            yield Usage(
                self.target.provider,
                self.target.model,
                usage.prompt_tokens,
                usage.completion_tokens,
            )

    def _adapt(self, message: Message) -> Message:
        """Fit tool calls to this provider, since another one may have made them."""
        if "tool_calls" not in message:
            return message
        calls = [
            {key: value for key, value in call.items() if key != "extra_content"}
            for call in message["tool_calls"]
        ]
        if self.target.provider == "gemini":
            for call, original in zip(calls, message["tool_calls"], strict=True):
                call["extra_content"] = original.get("extra_content", UNSIGNED_CALL)
        return message | {"tool_calls": calls}


class LLMRouter:
    """Uses the first available model, rests the ones that fail and waits out short rests."""

    def __init__(self, models: Sequence[TargetedLLM]):
        self.models = models
        self._resting_until: dict[LLMTarget, datetime] = {}

    async def stream(
        self, messages: Sequence[Message], tools: Sequence[Message]
    ) -> AsyncIterator[LLMEvent]:
        give_up_at = clock.utc_now() + timedelta(seconds=LONGEST_WAIT)
        while True:
            for model in self.models:
                if self._is_resting(model.target):
                    continue
                answered = False
                try:
                    async for event in model.stream(messages, tools):
                        answered = True
                        yield event
                    return
                except ModelUnavailableError as error:
                    self._rest(model.target, error)
                    if answered:
                        raise DomainError(
                            "LLM_INTERRUPTED",
                            "The reply was cut off. Your cart is safe; try again.",
                        ) from error
            await self._wait_for_a_model(give_up_at)

    def _rest(self, target: LLMTarget, error: ModelUnavailableError) -> None:
        logger.warning("%s is unavailable: %s", target, error)
        self._resting_until[target] = clock.utc_now() + timedelta(seconds=error.retry_after)

    async def _wait_for_a_model(self, give_up_at: datetime) -> None:
        now = clock.utc_now()
        back_at = min(self._resting_until.values(), default=now)
        if not now < back_at <= give_up_at:
            raise DomainError(
                "LLM_UNAVAILABLE",
                "Genie is busy right now. Your cart is safe; try again in a minute.",
            )
        await sleep((back_at - now).total_seconds())

    def _is_resting(self, target: LLMTarget) -> bool:
        until = self._resting_until.get(target)
        return until is not None and clock.utc_now() < until


def build_router(settings: Settings) -> LLMRouter:
    keys = {
        "gemini": settings.gemini_api_key,
        "groq": settings.groq_api_key,
        "openrouter": settings.openrouter_api_key,
    }
    http = httpx2.AsyncClient(timeout=TIMEOUT)
    targets = [LLMTarget.parse(text) for text in settings.llm_targets]
    return LLMRouter(
        [
            ChatModel(target, key.get_secret_value(), http)
            for target in targets
            if (key := keys[target.provider])
        ]
    )


def _collect_call(calls: dict[int, dict[str, Any]], part: Any) -> None:
    """Tool calls arrive in fragments that share an index."""
    call = calls.setdefault(
        part.index, {"id": "", "name": "", "arguments": "", "extra_content": None}
    )
    call["id"] = part.id or call["id"]
    call["name"] = part.function.name or call["name"]
    call["arguments"] += part.function.arguments or ""
    call["extra_content"] = getattr(part, "extra_content", None) or call["extra_content"]


def _parse_arguments(text: str) -> dict[str, Any]:
    """Broken JSON becomes no arguments, which the tool then rejects with a clear message."""
    try:
        arguments = json.loads(text or "{}")
    except json.JSONDecodeError:
        return {}
    return arguments if isinstance(arguments, dict) else {}


def _rest_seconds(error: Exception) -> float:
    if not isinstance(error, APIStatusError):
        return OUTAGE_REST
    if error.status_code == 429:
        try:
            return float(error.response.headers.get("retry-after", RATE_LIMIT_REST))
        except ValueError:
            return RATE_LIMIT_REST
    if error.status_code >= 500:
        return OUTAGE_REST
    return MISCONFIGURED_REST if error.status_code in {401, 403, 404} else 0
