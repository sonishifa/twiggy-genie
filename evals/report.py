"""Turns graded conversations into the numbers and table shown in the README."""

from collections import Counter
from statistics import mean, quantiles
from typing import Any

from transcript import Transcript

Result = dict[str, Any]


def summarise(results: list[Result]) -> dict[str, Any]:
    turns = [turn for result in results for turn in result["transcript"].turns]
    answered = [turn.seconds for turn in turns if not turn.error]
    return {
        "total": len(results),
        "passed": sum(not result["failed"] for result in results),
        "violations": sum(len(result["violations"]) for result in results),
        "tool_calls_per_request": round(
            len([c for t in turns for c in t.tool_calls]) / len(results), 1
        ),
        "p50_seconds": _percentile(answered, 50),
        "p95_seconds": _percentile(answered, 95),
        "tokens_per_request": round(mean(_tokens(result["transcript"]) for result in results)),
        "provider_errors": sum(len(result["provider_errors"]) for result in results),
        "models": dict(Counter(model for turn in turns for model in turn.models).most_common()),
    }


def markdown(results: list[Result]) -> str:
    summary = summarise(results)
    models = ", ".join(f"{model} ({calls})" for model, calls in summary["models"].items())
    lines = [
        "| Measure | Result |",
        "| --- | --- |",
        f"| Requests passed | {summary['passed']} of {summary['total']} |",
        f"| Broken limits (diet, allergens, budget, consent) | {summary['violations']} |",
        f"| Tool calls per request | {summary['tool_calls_per_request']} |",
        f"| Reply time, median | {summary['p50_seconds']} s |",
        f"| Reply time, 95th percentile | {summary['p95_seconds']} s |",
        f"| Tokens per request | {summary['tokens_per_request']:,} |",
        "| Cost | ₹0, on free tiers |",
        f"| Model errors, retried | {summary['provider_errors']} |",
        f"| Model calls | {models} |",
        "",
        "| # | Request | City | Result | Order | Tools | Models |",
        "| --- | --- | --- | --- | --- | --- | --- |",
        *(_row(result) for result in results),
    ]
    return "\n".join(lines) + "\n"


def _row(result: Result) -> str:
    transcript: Transcript = result["transcript"]
    outcome = f"failed: {', '.join(result['failed'])}" if result["failed"] else "passed"
    order = transcript.order
    bought = ", ".join(f"{i['quantity']} x {i['name']}" for i in order["items"]) if order else ""
    cells = [
        str(result["id"]),
        result["text"],
        result["profile"]["city"],
        outcome,
        f"{bought}, ₹{order['total']:,}" if order else "none",
        str(sum(len(turn.tool_calls) for turn in transcript.turns)),
        ", ".join(dict.fromkeys(m.split(":")[1] for t in transcript.turns for m in t.models)),
    ]
    return f"| {' | '.join(cells)} |"


def _tokens(transcript: Transcript) -> int:
    return sum(turn.tokens for turn in transcript.turns)


def _percentile(seconds: list[float], percent: int) -> float:
    if len(seconds) < 2:
        return seconds[0] if seconds else 0
    return round(quantiles(seconds, n=100, method="inclusive")[percent - 1], 1)
