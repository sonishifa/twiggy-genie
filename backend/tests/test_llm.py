import json

import httpx2
import pytest
from pydantic import SecretStr

from tests.fake_llm import FakeLLM
from twiggy.agent.llm import (
    ChatModel,
    LLMRouter,
    LLMTarget,
    ModelUnavailableError,
    TextDelta,
    ToolCall,
    Usage,
    build_router,
)
from twiggy.config import Settings
from twiggy.core.errors import DomainError

pytestmark = pytest.mark.anyio

MESSAGES = [{"role": "user", "content": "hello"}]
TARGET = LLMTarget(provider="groq", model="test-model")
SIGNED = {"google": {"thought_signature": "abc"}}
UNSIGNED_BY_GEMINI = {"google": {"thought_signature": "skip_thought_signature_validator"}}


async def collect(llm):
    return [event async for event in llm.stream(MESSAGES, [])]


def text_of(events):
    return "".join(event.text for event in events if isinstance(event, TextDelta))


async def test_the_first_model_answers_when_it_can():
    first, second = FakeLLM(["one"]), FakeLLM(["two"])
    assert text_of(await collect(LLMRouter([first, second]))) == "one"
    assert second.requests == []


async def test_a_limited_model_rests_for_as_long_as_it_asks(clock):
    limited = FakeLLM([ModelUnavailableError("limit reached", retry_after=30), "back"])
    backup = FakeLLM(["backup 1", "backup 2"])
    router = LLMRouter([limited, backup])

    assert text_of(await collect(router)) == "backup 1"
    clock.advance(seconds=29)
    assert text_of(await collect(router)) == "backup 2"
    clock.advance(seconds=1)
    assert text_of(await collect(router)) == "back"


async def test_a_model_is_never_switched_after_text_was_shown():
    broken = FakeLLM([["Here are", ModelUnavailableError("connection lost", retry_after=5)]])
    backup = FakeLLM(["unused"])
    shown = []
    with pytest.raises(DomainError) as error:
        async for event in LLMRouter([broken, backup]).stream(MESSAGES, []):
            shown.append(event)
    assert error.value.code == "LLM_INTERRUPTED"
    assert text_of(shown) == "Here are"
    assert backup.requests == []


async def test_a_short_rest_is_waited_out(clock, monkeypatch):
    waits = []

    async def sleep(seconds):
        waits.append(seconds)
        clock.advance(seconds=seconds)

    monkeypatch.setattr("twiggy.agent.llm.sleep", sleep)
    slow = FakeLLM([ModelUnavailableError("limit reached", retry_after=60)])
    quick = FakeLLM([ModelUnavailableError("limit reached", retry_after=4), "back"])
    assert text_of(await collect(LLMRouter([slow, quick]))) == "back"
    assert waits == [4]


async def test_all_models_unavailable():
    models = [FakeLLM([ModelUnavailableError("busy", retry_after=60)]) for _ in range(2)]
    router = LLMRouter(models)
    for _ in range(2):
        with pytest.raises(DomainError) as error:
            await collect(router)
        assert error.value.code == "LLM_UNAVAILABLE"
    assert [len(model.requests) for model in models] == [1, 1]


def sse(*chunks):
    lines = [f"data: {json.dumps(chunk)}\n\n" for chunk in chunks]
    return httpx2.Response(
        200,
        headers={"content-type": "text/event-stream"},
        text="".join([*lines, "data: [DONE]\n\n"]),
    )


def chunk(delta=None, **extra):
    choices = [{"index": 0, "delta": delta, "finish_reason": None}] if delta else []
    return {
        "id": "1",
        "object": "chat.completion.chunk",
        "created": 1,
        "model": "m",
        "choices": choices,
    } | extra


def tool_delta(index, name=None, arguments="", **extra):
    function = {"name": name, "arguments": arguments}
    call = {"index": index, "function": function} | ({"id": f"call-{index}"} if name else {})
    return chunk({"tool_calls": [call | extra]})


def model_answering(respond, target=TARGET):
    http = httpx2.AsyncClient(transport=httpx2.MockTransport(respond))
    return ChatModel(target, "secret-key", http)


async def test_a_streamed_answer_is_read_in_pieces():
    usage = {"prompt_tokens": 7, "completion_tokens": 3, "total_tokens": 10}
    model = model_answering(
        lambda _: sse(
            chunk({"content": "Hel"}),
            chunk({"content": "lo"}),
            tool_delta(0, "get_menu", '{"restaurant_'),
            tool_delta(0, arguments='id": "R001"}'),
            tool_delta(1, "view_cart"),
            chunk(usage=usage),
        )
    )
    assert await collect(model) == [
        TextDelta("Hel"),
        TextDelta("lo"),
        ToolCall("call-0", "get_menu", {"restaurant_id": "R001"}),
        ToolCall("call-1", "view_cart", {}),
        Usage("groq", "test-model", 7, 3),
    ]


async def test_provider_metadata_on_tool_calls_is_kept():
    model = model_answering(lambda _: sse(tool_delta(0, "view_cart", extra_content=SIGNED)))
    [call] = await collect(model)
    assert call.extra_content == SIGNED


@pytest.mark.parametrize(
    ("provider", "made_with", "sent_with"),
    [
        ("gemini", SIGNED, SIGNED),
        ("gemini", None, UNSIGNED_BY_GEMINI),
        ("groq", SIGNED, None),
        ("groq", None, None),
    ],
)
async def test_another_provider_can_continue_the_conversation(provider, made_with, sent_with):
    sent = []

    def respond(request):
        sent.append(json.loads(request.content))
        return sse(chunk({"content": "ok"}))

    messages = [
        {
            "role": "assistant",
            "tool_calls": [ToolCall("1", "view_cart", {}, made_with).as_message()],
        },
        {"role": "tool", "tool_call_id": "1", "content": "{}"},
    ]
    model = model_answering(respond, LLMTarget(provider=provider, model="m"))
    [_ async for _ in model.stream(messages, [])]
    assert sent[0]["messages"][0]["tool_calls"][0].get("extra_content") == sent_with


@pytest.mark.parametrize(
    ("status", "headers", "retry_after"),
    [
        (429, {"retry-after": "12"}, 12),
        (429, {}, 60),
        (503, {}, 10),
        (401, {}, 600),
        (404, {}, 600),
        (400, {}, 0),
    ],
)
async def test_provider_errors_say_how_long_to_wait(status, headers, retry_after):
    model = model_answering(lambda _: httpx2.Response(status, headers=headers, json={"error": {}}))
    with pytest.raises(ModelUnavailableError) as error:
        await collect(model)
    assert error.value.retry_after == retry_after
    assert "secret-key" not in str(error.value)


async def test_a_lost_connection_is_unavailable():
    def fail(request):
        raise httpx2.ConnectError("no route", request=request)

    with pytest.raises(ModelUnavailableError):
        await collect(model_answering(fail))


async def test_providers_without_a_key_are_skipped():
    settings = Settings(
        gemini_api_key=None,
        groq_api_key=SecretStr("key"),
        openrouter_api_key=None,
        llm_targets=["gemini:a", "groq:openai/b", "openrouter:c/d:free"],
    )
    router = build_router(settings)
    assert [str(model.target) for model in router.models] == ["groq:openai/b"]
