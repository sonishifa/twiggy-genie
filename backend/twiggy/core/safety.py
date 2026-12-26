import re
from collections.abc import Sequence

from twiggy.core.text import words
from twiggy.models import Diet, Dish

LABELLED_ALLERGENS = {"peanut", "tree_nut", "dairy", "gluten", "soy", "egg", "shellfish"}

_SYNONYMS = {
    "peanut": "groundnut moongfali mungfali",
    "tree_nut": "almond badam cashew hazelnut kaju pista pistachio walnut akhrot",
    "dairy": "milk lactose butter cheese cream curd ghee paneer yogurt doodh",
    "gluten": "wheat maida atta",
    "soy": "soya soybean",
    "egg": "anda",
    "shellfish": "prawn shrimp crab lobster",
}
_LABELS_BY_WORD = (
    {label: [label] for label in LABELLED_ALLERGENS}
    | {word: [label] for label, synonyms in _SYNONYMS.items() for word in synonyms.split()}
    | {"nut": ["peanut", "tree_nut"], "seafood": ["shellfish", "fish"]}
)
_SEPARATORS = re.compile(r"[,;/&+]|\band\b")
_NO_ALLERGY = {"", "none", "no", "nil", "na"}

_ALLOWED_VEG_TYPES = {
    Diet.VEG: {"veg"},
    Diet.JAIN: {"veg"},
    Diet.EGGETARIAN: {"veg", "egg"},
    Diet.NONVEG: {"veg", "egg", "nonveg"},
}


def allergens_named_by(word: str) -> list[str]:
    """Dataset labels for one singular word, such as "milk" or "nut"."""
    return _LABELS_BY_WORD.get(word, [])


def normalise_allergens(raw: Sequence[str]) -> list[str]:
    """Map what people type to dataset labels, keeping anything unrecognised."""
    entries = [part for text in raw for part in _SEPARATORS.split(text.lower())]
    return list(dict.fromkeys(label for entry in entries for label in _labels_for(entry)))


def _labels_for(entry: str) -> list[str]:
    phrase = " ".join(words(entry)).replace("tree nut", "tree_nut")
    if phrase in _NO_ALLERGY:
        return []
    known = [label for word in phrase.split() for label in allergens_named_by(word)]
    return known or [phrase]


def diet_conflict(dish: Dish, diet: str) -> str | None:
    if dish.veg_type not in _ALLOWED_VEG_TYPES[Diet(diet)]:
        return f"{dish.veg_type} dish does not fit a {diet} diet"
    if diet == Diet.JAIN and not dish.jain_friendly:
        return "not Jain-friendly"
    return None


def allergen_conflicts(dish: Dish, allergens: list[str]) -> list[str]:
    dish_name = dish.name.lower()
    conflicts = [f"contains {allergen}" for allergen in allergens if allergen in dish.allergens]
    return conflicts + [
        f"name mentions {allergen}"
        for allergen in unverifiable_allergens(allergens)
        if allergen in dish_name
    ]


def blocked_reasons(dish: Dish, diet: str, allergens: list[str]) -> list[str]:
    """Why this person must not be served the dish. Empty means it is allowed."""
    conflict = diet_conflict(dish, diet)
    return ([conflict] if conflict else []) + allergen_conflicts(dish, allergens)


def unverifiable_allergens(allergens: list[str]) -> list[str]:
    """Allergens the dataset has no label for, so only dish names can be checked."""
    return [allergen for allergen in allergens if allergen not in LABELLED_ALLERGENS]


def allergen_warnings(allergens: list[str]) -> list[str]:
    return [
        f"The menu has no '{allergen}' label, so only dish names were checked. "
        "Ask the restaurant before ordering."
        for allergen in unverifiable_allergens(allergens)
    ]
