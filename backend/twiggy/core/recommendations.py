"""New dishes someone may like, learned from their own past orders.

Safety rules choose the candidates. The taste model only puts them in order.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from twiggy.core import clock
from twiggy.core.catalogue import allowed_dishes, dish_eta, suggested_dish
from twiggy.core.moment import Moment, current_moment
from twiggy.core.taste import DishSpace, Vector, are_related, similarity, taste_of
from twiggy.core.text import dish_kind
from twiggy.core.views import PickedDish
from twiggy.models import Dish, Order, OrderItem, OrderStatus, Profile, User

MOST_PICKS = 4
HALF_LIFE_DAYS = 30
RECENT_DISHES = 50
SLOWEST_MINUTES = 90

# How much each part counts towards a dish's score. Every part is between 0 and 1.
TASTE, MOMENT, RATING, SPEED = 0.6, 0.15, 0.15, 0.1
# Taken off for being like a dish already picked, so the picks are not all the same.
SAMENESS = 0.3


@dataclass(frozen=True)
class _Liked:
    dish: Dish
    vector: Vector
    weight: float


def recommend(
    session: Session, user: User, avoid_allergens: Sequence[str] = ()
) -> list[PickedDish]:
    past = _past_dishes(session, user)
    if not past:
        return []
    profile = user.profile
    allowed = allowed_dishes(session, profile, avoid_allergens)
    space = DishSpace(allowed)
    now = clock.utc_now()
    liked = [_Liked(dish, space.vector(dish), _recency(placed_at, now)) for dish, placed_at in past]
    tried = {dish_kind(order.dish.name) for order in liked}
    new = [
        dish
        for dish in allowed
        if dish_kind(dish.name) not in tried and dish.price <= (profile.budget or dish.price)
    ]
    vectors = {dish.id: space.vector(dish) for dish in new}
    reasons = {
        dish.id: reason for dish in new if (reason := _reason(liked, dish, vectors[dish.id]))
    }
    candidates = [dish for dish in new if dish.id in reasons]
    taste = taste_of((order.vector, order.weight) for order in liked)
    matches = {dish.id: similarity(taste, vectors[dish.id]) for dish in candidates}
    best_match = max(matches.values(), default=1)
    moment = current_moment(profile.city)
    scores = {
        dish.id: TASTE * matches[dish.id] / best_match + _appeal(dish, profile, moment)
        for dish in candidates
    }
    return [
        PickedDish(**suggested_dish(dish, profile).model_dump(), because_of=reasons[dish.id])
        for dish in _varied(candidates, scores, vectors)
    ]


def _past_dishes(session: Session, user: User) -> list[tuple[Dish, datetime]]:
    query = (
        select(Dish, Order.placed_at)
        .join(OrderItem, OrderItem.dish_id == Dish.id)
        .join(Order, OrderItem.order_id == Order.id)
        .where(
            Order.user_id == user.id,
            Order.status != OrderStatus.CANCELLED,
            OrderItem.member_name.is_(None),
        )
        .options(joinedload(Dish.restaurant))
        .order_by(Order.placed_at.desc())
        .limit(RECENT_DISHES)
    )
    return [(dish, placed_at) for dish, placed_at in session.execute(query)]


def _recency(placed_at: datetime, now: datetime) -> float:
    days = (now - placed_at).total_seconds() / 86_400
    return 0.5 ** (days / HALF_LIFE_DAYS)


def _appeal(dish: Dish, profile: Profile, moment: Moment) -> float:
    """What makes a dish a good choice for anyone right now."""
    speed = max(0, 1 - dish_eta(dish, profile) / SLOWEST_MINUTES)
    return MOMENT * moment.suits(dish) + RATING * dish.rating / 5 + SPEED * speed


def _varied(
    candidates: list[Dish], scores: dict[str, float], vectors: dict[str, Vector]
) -> list[Dish]:
    """The best score first, then the best of what is still different from the picks so far."""
    best_of_kind: dict[str, Dish] = {}
    for dish in sorted(candidates, key=lambda dish: scores[dish.id], reverse=True):
        best_of_kind.setdefault(dish_kind(dish.name), dish)
    remaining, picks = list(best_of_kind.values()), []

    def score(dish: Dish) -> float:
        likeness = (similarity(vectors[dish.id], vectors[pick.id]) for pick in picks)
        return scores[dish.id] - SAMENESS * max(likeness, default=0)

    while remaining and len(picks) < MOST_PICKS:
        pick = max(remaining, key=score)
        remaining.remove(pick)
        picks.append(pick)
    return picks


def _reason(liked: list[_Liked], dish: Dish, vector: Vector) -> str | None:
    """The past dish that best explains this one, if any is related to it."""
    related = [order for order in liked if are_related(order.dish, dish)]
    if not related:
        return None
    closest = max(related, key=lambda order: order.weight * similarity(order.vector, vector))
    return dish_kind(closest.dish.name)
