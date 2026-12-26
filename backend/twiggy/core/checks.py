"""What a preview has already verified, in words a person can read at a glance."""

from collections.abc import Sequence

from twiggy.core.safety import LABELLED_ALLERGENS, normalise_allergens
from twiggy.models import Cart, Diet, Profile

_DIETS = {Diet.VEG: "Veg", Diet.JAIN: "Jain", Diet.EGGETARIAN: "Egg and veg only"}


def passed_checks(
    cart: Cart, profile: Profile, total: int, max_total: int | None, avoid_allergens: Sequence[str]
) -> list[str]:
    """Only for a cart that has passed every rule. Allergens without a menu label are left out."""
    if any(item.member for item in cart.items):
        food = ["Each person's diet and allergies"]
    else:
        diet = _DIETS.get(Diet(profile.diet))
        avoided = dict.fromkeys([*profile.allergens, *normalise_allergens(avoid_allergens)])
        food = [diet] if diet else []
        food += [f"No {name.replace('_', ' ')}" for name in avoided if name in LABELLED_ALLERGENS]
    return food + _spending(total, max_total, profile.budget)


def _spending(total: int, max_total: int | None, budget: int | None) -> list[str]:
    if max_total is not None:
        return [f"Within ₹{max_total:,}"]
    if budget and total <= budget:
        return [f"Within your ₹{budget:,} budget"]
    return []
