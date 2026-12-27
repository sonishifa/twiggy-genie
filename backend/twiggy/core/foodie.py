"""The dishes someone has tried so far, and the title that earns them."""

from collections import Counter

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from twiggy.core.safety import blocked_reasons
from twiggy.core.text import dish_kind
from twiggy.models import Dish, Order, OrderItem, OrderStatus, User

_TITLES = {
    "Biryani": "Biryani Boss",
    "Chinese": "Noodle Ninja",
    "Desserts": "Meetha Master",
    "Healthy": "Salad Star",
    "North Indian": "Tadka Titan",
    "Seafood": "Seafood Sitara",
    "South Indian": "Dosa Dost",
    "Street Food": "Chaat Champion",
}


class CollectedDish(BaseModel):
    name: str
    # 0 when it is still to be tried.
    times_ordered: int


class Foodie(BaseModel):
    # Missing until a first order is delivered.
    title: str | None
    # Most ordered first, then those left to try.
    dishes: list[CollectedDish]


def foodie(session: Session, user: User) -> Foodie:
    profile = user.profile
    cuisines: dict[str, str] = {}
    possible = set()
    for dish in session.scalars(select(Dish).options(joinedload(Dish.restaurant))):
        kind = dish_kind(dish.name)
        cuisines[kind] = dish.restaurant.cuisine
        if not blocked_reasons(dish, profile.diet, profile.allergens):
            possible.add(kind)
    tried = _delivered(session, user)
    kinds = sorted(possible | tried.keys(), key=lambda kind: (-tried[kind], kind))
    return Foodie(
        title=_title({kind: tried[kind] for kind in kinds if tried[kind]}, cuisines),
        dishes=[CollectedDish(name=kind, times_ordered=tried[kind]) for kind in kinds],
    )


def _delivered(session: Session, user: User) -> Counter[str]:
    """How many orders brought each kind of dish. Food for friends is theirs."""
    rows = session.execute(
        select(OrderItem.name, func.count(Order.id.distinct()))
        .join(Order)
        .where(
            Order.user_id == user.id,
            Order.status == OrderStatus.DELIVERED,
            OrderItem.member_name.is_(None),
        )
        .group_by(OrderItem.name)
    )
    tried: Counter[str] = Counter()
    for name, times in rows:
        tried[dish_kind(name)] += times
    return tried


def _title(tried: dict[str, int], cuisines: dict[str, str]) -> str | None:
    """From the cuisine ordered most. On a tie, the dish listed first decides."""
    if not tried:
        return None
    paneer = sum(times for kind, times in tried.items() if "Paneer" in kind)
    if paneer * 2 > sum(tried.values()):
        return "Paneer Premi"
    favourites: Counter[str] = Counter()
    for kind, times in tried.items():
        favourites[cuisines[kind]] += times
    return _TITLES[favourites.most_common(1)[0][0]]
