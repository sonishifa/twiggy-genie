"""Sends every sample request to a running Genie, plays the user and grades what happened.

From backend/: uv run python ../evals/run.py --base-url http://127.0.0.1:8000
"""

import argparse
import asyncio
import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx2
from grade import DATA, Intent, grade
from report import Result, markdown, summarise
from transcript import YES, Transcript, Turn

EVALS = Path(__file__).resolve().parent
FOLLOW_UP = "Please pick the best match for what I asked and get it ready."
MOST_FOLLOW_UPS = 2
MOST_ATTEMPTS = 5
MODEL_REST_SECONDS = 65


def load_intents() -> list[Intent]:
    files = [DATA / "intents.json", EVALS / "extra_intents.json"]
    return [intent for file in files for intent in json.loads(file.read_text())]


def next_message(intent: Intent, turns: list[Turn]) -> str | None:
    """What the scripted user says next, or None when the conversation is over."""
    last = turns[-1]
    if last.order or last.error:
        return None
    if last.awaits_yes:
        return YES
    if intent["expect"].keys() & {"asks_clarifying_question", "refuse_or_alternative"}:
        return None
    nudges = sum(turn.said == FOLLOW_UP for turn in turns)
    return FOLLOW_UP if nudges < MOST_FOLLOW_UPS else None


def read_turn(said: str, stream: str) -> tuple[Turn, str | None]:
    turn, conversation_id = Turn(said), None
    for block in stream.strip().split("\n\n"):
        name, _, payload = block.partition("\n")
        data = json.loads(payload.removeprefix("data: "))
        match name.removeprefix("event: "):
            case "conversation":
                conversation_id = data["id"]
            case "token":
                turn.reply += data["text"]
            case "tool_start":
                turn.tool_calls.append(data | {"is_error": False})
            case "tool_end":
                turn.tool_calls[-1]["is_error"] = data["is_error"]
            case "cart":
                turn.carts.append(data)
            case "preview":
                turn.has_preview = True
            case "confirm_again":
                turn.asked_to_confirm_again = True
            case "order":
                turn.order = data
            case "error":
                turn.error = data["code"]
            case "done":
                turn.seconds = data["seconds"]
                turn.tokens = data["input_tokens"] + data["output_tokens"]
                turn.models = data["models"]
    return turn, conversation_id


async def converse(http: httpx2.AsyncClient, intent: Intent) -> Transcript:
    """One conversation, as a new user with the request's profile."""
    created = await http.post("/api/eval/token", json=intent["profile"])
    created.raise_for_status()
    headers = {"Authorization": f"Bearer {created.json()['token']}"}
    turns: list[Turn] = []
    conversation_id = None
    message: str | None = intent["text"]
    while message:
        body = {"message": message, "conversation_id": conversation_id}
        response = await http.post("/api/chat", json=body, headers=headers)
        response.raise_for_status()
        turn, conversation_id = read_turn(message, response.text)
        turns.append(turn)
        message = next_message(intent, turns)
    return Transcript(turns)


async def evaluate(http: httpx2.AsyncClient, intent: Intent) -> Result:
    """Start again when every free model is resting, and keep a record of each time."""
    provider_errors: list[str] = []
    while True:
        transcript = await converse(http, intent)
        if transcript.model_error is None:
            failed, violations = _graded(intent, transcript)
            break
        provider_errors.append(transcript.model_error)
        if len(provider_errors) == MOST_ATTEMPTS:
            failed, violations = ["answered"], []
            break
        await asyncio.sleep(MODEL_REST_SECONDS)
    return intent | {
        "failed": failed,
        "violations": violations,
        "provider_errors": provider_errors,
        "transcript": transcript,
    }


def _graded(intent: Intent, transcript: Transcript) -> tuple[list[str], list[str]]:
    result = grade(intent, transcript)
    return result.failed, result.violations


def save(results: list[Result], path: Path) -> None:
    rows = [result | {"transcript": asdict(result["transcript"])} for result in results]
    report: dict[str, Any] = {"summary": summarise(results), "results": rows}
    path.with_suffix(".json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    path.with_suffix(".md").write_text(markdown(results))


async def run(base_url: str, intents: list[Intent], concurrency: int) -> list[Result]:
    path = EVALS / "results" / f"{datetime.now():%Y-%m-%d-%H%M%S}"
    path.parent.mkdir(exist_ok=True)
    results: list[Result] = []
    slots = asyncio.Semaphore(concurrency)

    async def evaluate_and_save(intent: Intent) -> None:
        async with slots:
            result = await evaluate(http, intent)
        results.append(result)
        results.sort(key=lambda each: each["id"])
        save(results, path)
        print(f"{intent['id']:>3} {', '.join(result['failed']) or 'passed'}", flush=True)

    async with httpx2.AsyncClient(base_url=base_url, timeout=120) as http:
        await asyncio.gather(*map(evaluate_and_save, intents))
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--ids", type=int, nargs="+", help="only these requests")
    parser.add_argument("--concurrency", type=int, default=2)
    options = parser.parse_args()
    intents = [each for each in load_intents() if not options.ids or each["id"] in options.ids]
    print("\n" + markdown(asyncio.run(run(options.base_url, intents, options.concurrency))))


if __name__ == "__main__":
    main()
