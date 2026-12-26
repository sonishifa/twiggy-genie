import re
import unicodedata

# Hindi speech recognition writes Devanagari. These are the words that code checks for.
_ROMANISED = {
    unicodedata.normalize("NFC", hindi): roman
    for roman, spellings in {
        "moongfali": "मूंगफली मूँगफली मुंगफली",
        "peanut": "पीनट पीनट्स",
        "nut": "नट नट्स",
        "badam": "बादाम",
        "kaju": "काजू",
        "akhrot": "अखरोट",
        "pista": "पिस्ता",
        "doodh": "दूध",
        "dairy": "डेयरी",
        "gluten": "ग्लूटेन",
        "wheat": "गेहूं गेहूँ",
        "maida": "मैदा",
        "soya": "सोया",
        "anda": "अंडा अंडे अण्डा",
        "prawn": "झींगा झींगे",
        "crab": "केकड़ा",
        "seafood": "सीफूड",
        "allergy": "एलर्जी",
        "nahi": "नहीं नही",
        "bina": "बिना",
        "aur": "और",
        "ya": "या",
        "se": "से",
        "kam": "कम",
        "ke": "के",
        "andar": "अंदर अन्दर",
        "rupaye": "रुपये रुपए रुपया रूपये",
        "teekha": "तीखा तीखी तीखे",
    }.items()
    for hindi in spellings.split()
}
_DEVANAGARI_WORD = re.compile(r"[\u0900-\u0963]+")


def romanise(text: str) -> str:
    """Write known Hindi words in Latin letters and leave everything else alone."""
    text = unicodedata.normalize("NFC", text)
    return _DEVANAGARI_WORD.sub(lambda word: _ROMANISED.get(word[0], word[0]), text)


def words(text: str) -> list[str]:
    """Lowercase words in singular form, so "Peanuts" and "peanut" compare equal."""
    return [_singular(word) for word in re.findall(r"[^\W_]+", romanise(text).lower())]


def dish_kind(name: str) -> str:
    """A dish's name without its size, so "Masala Dosa (Large)" becomes "Masala Dosa"."""
    return name.split(" (")[0]


def _singular(word: str) -> str:
    return word[:-1] if word.endswith("s") and not word.endswith("ss") else word
