from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from twiggy.core.cart import check_orderable
from twiggy.core.errors import DomainError
from twiggy.core.text import words
from twiggy.core.views import UsualDish
from twiggy.models import Dish, Order, OrderItem, OrderStatus, Profile, User

MOST_USUAL = 5


def usual_dishes(
    session: Session, user: User, restaurant_query: str | None = None
) -> list[UsualDish]:
    """The user's most ordered dishes, at today's price and checked against today's profile."""
    times_ordered = func.count(Order.id.distinct())
    history = (
        select(
            OrderItem.dish_id, times_ordered.label("times"), func.max(Order.placed_at).label("last")
        )
        .join(Order)
        .where(
            Order.user_id == user.id,
            Order.status != OrderStatus.CANCELLED,
            OrderItem.member_name.is_(None),
        )
        .group_by(OrderItem.dish_id)
        .subquery()
    )
    rows = session.execute(
        select(Dish, history.c.times)
        .join(history, history.c.dish_id == Dish.id)
        .options(joinedload(Dish.restaurant))
        .order_by(history.c.times.desc(), history.c.last.desc())
    ).all()
    wanted = set(words(restaurant_query or ""))
    return [
        UsualDish(
            dish_id=dish.id,
            name=dish.name,
            restaurant_name=dish.restaurant.name,
            price=dish.price,
            times_ordered=times,
            blocked_reason=_blocked_reason(dish, user.profile),
        )
        for dish, times in rows
        if wanted <= set(words(dish.restaurant.name))
    ][:MOST_USUAL]


def _blocked_reason(dish: Dish, profile: Profile) -> str | None:
    try:
        check_orderable(dish, profile)
    except DomainError as error:
        return error.message
    return None
