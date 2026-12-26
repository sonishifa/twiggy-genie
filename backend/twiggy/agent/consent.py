import re
import unicodedata

_AGREEMENT = [
    *"yes yeah yep yup ok okay sure confirm confirmed".split(),
    *["go ahead", "do it", "order it", "place it"],
    *["place order", "place the order", "place my order"],
    *"haan han ji bilkul karo kardo".split(),
    *["kar do", "order kar do", "theek hai", "thik hai"],
    *["हाँ", "हां", "जी", "कर दो", "ऑर्डर कर दो", "ठीक है"],
]
_JOINING_WORDS = {"and", "please", "pls", "thanks", "genie"}


def _normalise(text: str) -> str:
    """Lowercase words only. Combining marks are kept because Hindi vowels use them."""
    kept = (
        character if unicodedata.category(character)[0] in "LMN" else " "
        for character in unicodedata.normalize("NFC", text.lower())
    )
    return " ".join("".join(kept).split())


_CLEAR_YES = re.compile(rf"(?:(?:{'|'.join(map(_normalise, _AGREEMENT))})(?: |$))+")


def is_clear_yes(text: str) -> bool:
    """Whether the whole message is agreement. Anything unrecognised means no."""
    if "?" in text:
        return False
    words = [word for word in _normalise(text).split() if word not in _JOINING_WORDS]
    return bool(_CLEAR_YES.fullmatch(" ".join(words)))
