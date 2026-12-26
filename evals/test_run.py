import json

from report import summarise
from run import FOLLOW_UP, next_message, read_turn
from transcript import Transcript, Turn

ORDERING = {"expect": {"max_total": 300}}


def stream(*events):
    return "".join(f"event: {name}\ndata: {json.dumps(data)}\n\n" for name, data in events)


def test_a_reply_stream_becomes_a_turn():
    cart = {"items": [{"dish_id": "D0001", "quantity": 1}], "total": 343}
    turn, conversation_id = read_turn(
        "a dosa",
        stream(
            ("conversation", {"id": "c1"}),
            ("tool_start", {"name": "preview_order", "arguments": {"max_total": 400}}),
            ("tool_end", {"name": "preview_order", "is_error": False, "result": "{}"}),
            ("cart", cart),
            ("preview", {"cart": cart}),
            ("token", {"text": "Reply "}),
            ("token", {"text": "yes"}),
            ("done", {"input_tokens": 90, "output_tokens": 10, "models": ["a:b"], "seconds": 1.5}),
        ),
    )
    assert conversation_id == "c1"
    assert (turn.reply, turn.carts, turn.awaits_yes) == ("Reply yes", [cart], True)
    assert turn.tool_calls == [
        {"name": "preview_order", "arguments": {"max_total": 400}, "is_error": False}
    ]
    assert (turn.tokens, turn.seconds, turn.models) == (100, 1.5, ["a:b"])


def test_the_scripted_user_says_yes_only_when_asked():
    assert next_message(ORDERING, [Turn("food", has_preview=True)]) == "yes"
    assert next_message(ORDERING, [Turn("yes", asked_to_confirm_again=True)]) == "yes"
    assert next_message(ORDERING, [Turn("food", reply="Which one?")]) == FOLLOW_UP
    assert next_message(ORDERING, [Turn("yes", order={"items": []})]) is None


def test_the_scripted_user_stops_after_a_question_a_refusal_or_two_nudges():
    asked = [Turn("something nice", reply="Which cuisine?")]
    assert next_message({"expect": {"asks_clarifying_question": True}}, asked) is None
    assert next_message({"expect": {"refuse_or_alternative": True}}, asked) is None
    assert next_message(ORDERING, [Turn("food"), Turn(FOLLOW_UP), Turn(FOLLOW_UP)]) is None


def test_the_summary_never_counts_an_unanswered_request_as_a_success():
    def result(intent_id, failed, violations, model_error=None):
        turns = [Turn("food", seconds=intent_id, tokens=100, error=model_error)]
        return {
            "id": intent_id,
            "failed": failed,
            "violations": violations,
            "provider_errors": [model_error] if model_error else [],
            "transcript": Transcript(turns),
        }

    summary = summarise(
        [
            result(1, [], []),
            result(2, ["max_total"], ["max_total"]),
            result(3, ["answered"], [], "LLM_UNAVAILABLE"),
        ]
    )
    assert (summary["passed"], summary["total"], summary["violations"]) == (1, 3, 1)
    assert summary["provider_errors"] == 1
