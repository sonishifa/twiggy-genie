"""Learns what makes dishes alike from the menu itself, as TF-IDF vectors compared by angle."""

import math
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence

from twiggy.core.text import dish_kind, words
from twiggy.models import Dish

Vector = dict[str, float]

_PRICE_STEP = 150
# In names of dishes that have little else in common.
_COMMON_WORDS = {"masala", "veg"}


class DishSpace:
    """Places dishes so that similar ones are close together.

    A detail that few dishes share, such as "paneer", counts for more than a common one.
    """

    def __init__(self, dishes: Sequence[Dish]):
        self._total = len(dishes)
        self._seen_in = Counter(detail for dish in dishes for detail in _details(dish))

    def vector(self, dish: Dish) -> Vector:
        return _unit({detail: self._rarity(detail) for detail in _details(dish)})

    def _rarity(self, detail: str) -> float:
        return math.log((1 + self._total) / (1 + self._seen_in[detail])) + 1


def similarity(one: Vector, other: Vector) -> float:
    """1 for the same direction, 0 for nothing in common."""
    return sum(weight * other.get(detail, 0) for detail, weight in one.items())


def are_related(one: Dish, other: Dish) -> bool:
    """Whether people would see the likeness: the same cuisine, or a word such as "paneer"."""
    return bool(_main_details(one) & _main_details(other))


def taste_of(orders: Iterable[tuple[Vector, float]]) -> Vector:
    """The weighted average of the dishes someone ordered."""
    total: defaultdict[str, float] = defaultdict(float)
    for vector, weight in orders:
        for detail, value in vector.items():
            total[detail] += value * weight
    return _unit(total)


def _main_details(dish: Dish) -> set[str]:
    name = set(words(dish_kind(dish.name))) - _COMMON_WORDS
    return name | {f"cuisine {dish.restaurant.cuisine}"}


def _details(dish: Dish) -> set[str]:
    return _main_details(dish) | {
        f"diet {dish.veg_type}",
        f"spice {dish.spice_level // 2}",
        f"price {dish.price // _PRICE_STEP}",
    }


def _unit(vector: Mapping[str, float]) -> Vector:
    length = math.sqrt(sum(value * value for value in vector.values()))
    return {detail: value / length for detail, value in vector.items()} if length else {}
