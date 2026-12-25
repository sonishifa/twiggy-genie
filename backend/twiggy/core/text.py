import re


def words(text: str) -> list[str]:
    """Lowercase words in singular form, so "Peanuts" and "peanut" compare equal."""
    return [_singular(word) for word in re.findall(r"[^\W_]+", text.lower())]


def _singular(word: str) -> str:
    return word[:-1] if word.endswith("s") and not word.endswith("ss") else word
