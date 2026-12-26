"""Finds the dishes a reply offers, so the website can show them as cards."""

import re
from collections.abc import Iterator
from typing import Any

from twiggy.core.text import dish_kind
from twiggy.core.views import PickedDish, SuggestedDish

MOST_OFFERS = 4


def offered_dishes(results: list[dict[str, Any]], reply: str) -> list[SuggestedDish]:
    """Dishes from tool results that the reply names, in the reply's order."""
    dishes = [dish for result in results for dish in _dishes_in(result)]
    names = {dish_kind(dish.name).lower() for dish in dishes}
    text = reply.lower()
    offers = {}
    for line in text.splitlines():
        for name in _names_in(line, names):
            same_dish = [dish for dish in dishes if dish_kind(dish.name).lower() == name]
            best = max(same_dish, key=lambda dish: _closeness(dish, line, text))
            offers[best.dish_id] = best
    return list(offers.values())[:MOST_OFFERS]


def _dishes_in(result: dict[str, Any]) -> Iterator[SuggestedDish]:
    """From a search, a menu or past orders. A menu has dishes the user may not order."""
    if "picked_for_you" in result:
        yield from map(PickedDish.model_validate, result["picked_for_you"])
        return
    is_menu = "restaurant" in result
    menu = [{**result["restaurant"], "dishes": result["dishes"]}] if is_menu else []
    for restaurant in menu or result["restaurants"]:
        for dish in restaurant["dishes"]:
            if dish.get("allowed", True):
                yield SuggestedDish(
                    dish_id=dish["id"],
                    name=dish["name"],
                    restaurant_name=restaurant["name"],
                    price=dish["price"],
                    eta_minutes=dish["eta_minutes"],
                )


def _names_in(line: str, names: set[str]) -> list[str]:
    """Longer names are looked for first, as they may contain shorter ones."""
    longest_first = "|".join(map(re.escape, sorted(names, key=len, reverse=True)))
    return re.findall(rf"\b(?:{longest_first})\b", line) if names else []


def _closeness(dish: SuggestedDish, line: str, text: str) -> tuple[bool | int, ...]:
    """How well a dish fits a line that names it. Restaurants and sizes often share dish names."""
    restaurant = re.compile(rf"\b{re.escape(dish.restaurant_name.lower())}\b")
    return (
        bool(restaurant.search(line)),
        bool(restaurant.search(text)),
        bool(re.search(rf"₹{dish.price:,}\b|₹{dish.price}\b", line)),
        dish.name.lower() in line,
        len(dish.name),
    )
