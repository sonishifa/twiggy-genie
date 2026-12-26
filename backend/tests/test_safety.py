import pytest

from twiggy.core.safety import blocked_reasons, normalise_allergens, unverifiable_allergens
from twiggy.models import Diet, Dish


def dish(veg_type="veg", jain_friendly=False, allergens=(), name="Test Dish"):
    return Dish(
        name=name, veg_type=veg_type, jain_friendly=jain_friendly, allergens=list(allergens)
    )


@pytest.mark.parametrize(
    ("diet", "veg_type", "jain_friendly", "allowed"),
    [
        (Diet.VEG, "veg", False, True),
        (Diet.VEG, "egg", False, False),
        (Diet.VEG, "nonveg", False, False),
        (Diet.JAIN, "veg", True, True),
        (Diet.JAIN, "veg", False, False),
        (Diet.JAIN, "egg", False, False),
        (Diet.JAIN, "nonveg", False, False),
        (Diet.EGGETARIAN, "veg", False, True),
        (Diet.EGGETARIAN, "egg", False, True),
        (Diet.EGGETARIAN, "nonveg", False, False),
        (Diet.NONVEG, "veg", False, True),
        (Diet.NONVEG, "egg", False, True),
        (Diet.NONVEG, "nonveg", False, True),
    ],
)
def test_diet_rules(diet, veg_type, jain_friendly, allowed):
    reasons = blocked_reasons(dish(veg_type, jain_friendly), diet, [])
    assert (reasons == []) is allowed


def test_allergen_blocks_and_is_named():
    reasons = blocked_reasons(dish(allergens=["peanut", "soy"]), Diet.VEG, ["peanut"])
    assert reasons == ["contains peanut"]


def test_unrelated_allergen_does_not_block():
    assert blocked_reasons(dish(allergens=["soy"]), Diet.VEG, ["peanut"]) == []


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (["Peanuts"], ["peanut"]),
        (["MILK"], ["dairy"]),
        (["nuts"], ["peanut", "tree_nut"]),
        (["prawns"], ["shellfish"]),
        (["eggs"], ["egg"]),
        (["wheat"], ["gluten"]),
        (["tree nuts"], ["tree_nut"]),
        (["tree-nut"], ["tree_nut"]),
        (["Peanut allergy"], ["peanut"]),
        (["moongfali"], ["peanut"]),
        (["मूंगफली"], ["peanut"]),
        (["soy", " Soya "], ["soy"]),
        (["fish"], ["fish"]),
        (["milk and tree nuts"], ["dairy", "tree_nut"]),
        (["peanuts, fish"], ["peanut", "fish"]),
        (["tree nut allergy & egg"], ["tree_nut", "egg"]),
        (["", "none"], []),
    ],
)
def test_allergens_are_normalised(raw, expected):
    assert normalise_allergens(raw) == expected


def test_allergen_without_a_label_is_matched_by_name_and_reported():
    assert blocked_reasons(dish("nonveg", name="Fish Fry (Large)"), Diet.NONVEG, ["fish"]) == [
        "name mentions fish"
    ]
    assert unverifiable_allergens(["fish", "peanut"]) == ["fish"]
