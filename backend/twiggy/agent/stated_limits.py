"""Limits people state in chat, read by code so they hold even if the model misses them."""

import re
from collections.abc import Iterable, Sequence
from typing import Any

from twiggy.core.safety import allergens_named_by
from twiggy.core.text import romanise, words

_AMOUNT = r"(?:₹|rs\.?|inr)?\s*(\d[\d,]*)\b"
_NOT_MONEY = r"(?!\s*(?:min|hour|hr|km|kilomet|people|person|star|each|per\b|%))"
_LIMIT_FIRST = re.compile(
    r"\b(?:under|below|within|less than|not more than|at most|up ?to|max|maximum)\s*"
    + _AMOUNT
    + _NOT_MONEY
)
_AMOUNT_FIRST = re.compile(_AMOUNT + r"\s*(?:rs|rupees|rupaye)?\s*(?:ke andar|se kam)\b")
_LIMIT_LIFTED = re.compile(
    r"\b(?:any price|no limit|koi limit nahi|(?:ignore|forget) (?:the |my )?(?:limit|budget)"
    r"|(?:higher|more)(?: price)? is (?:fine|ok|okay)|(?:zyada|upar|mehnga) (?:bhi )?chalega)\b"
)

_ALLERGY_PHRASES = [["allergic", "to"], ["allergy", "to"], ["avoid"], ["without"], ["no"], ["bina"]]
_WORDS_AFTER_ALLERGEN = {"free", "allergy", "nahi", "nahin"}
_LIST_WORDS = {"and", "or", "any", "tree", "aur", "ya", "se"}
# "No butter" is usually about one dish, not every dairy product.
_INGREDIENTS_NOT_ALLERGIES = {"butter", "paneer", "cheese", "cream", "curd", "ghee"}


def stated_max_total(text: str) -> int | None:
    text = romanise(text).lower()
    match = _LIMIT_FIRST.search(text) or _AMOUNT_FIRST.search(text)
    return int(match.group(1).replace(",", "")) if match else None


def lasting_max_total(messages: Sequence[dict[str, Any]]) -> int | None:
    """The limit still waiting to be met. A preview meets it, and so ends it."""
    for message in reversed(messages):
        content = message["content"] or ""
        if message["role"] == "tool" and '"confirmation_id"' in content:
            return None
        if message["role"] == "user":
            limit = stated_max_total(content)
            if limit is not None or _LIMIT_LIFTED.search(romanise(content).lower()):
                return limit
    return None


def stated_allergens(texts: Iterable[str]) -> list[str]:
    found = [label for text in texts for label in _allergens_in(words(text))]
    return list(dict.fromkeys(found))


def _allergens_in(message: list[str]) -> list[str]:
    found: list[str] = []
    for position, word in enumerate(message):
        for phrase in _ALLERGY_PHRASES:
            end = position + len(phrase)
            negated = position > 0 and message[position - 1] in {"not", "no"}
            if message[position:end] == phrase and not negated:
                found += _leading_allergens(message[end:])
        if word in _WORDS_AFTER_ALLERGEN:
            found += _leading_allergens(message[:position][::-1])
    return found


def _leading_allergens(following: Sequence[str]) -> list[str]:
    """Allergens at the start of the words, stopping at the first unrelated one."""
    found: list[str] = []
    for word in following:
        labels = [] if word in _INGREDIENTS_NOT_ALLERGIES else allergens_named_by(word)
        if not labels and word not in _LIST_WORDS:
            break
        found += labels
    return found
