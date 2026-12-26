"""Puts a past order's dishes back in the cart, checked against today's profile and menu."""

from sqlalchemy.orm import Session

from twiggy.core.cart import add_item, empty_cart, load_cart, view
from twiggy.core.errors import DomainError
from twiggy.core.orders import load_current_order
from twiggy.core.views import CartView
from twiggy.models import User


def reorder(session: Session, user: User, order_id: str, replace_cart: bool = False) -> CartView:
    order = load_current_order(session, user, order_id)
    own_items = [item for item in order.items if item.member_name is None]
    if not own_items:
        raise DomainError("NOTHING_TO_REORDER", "Every dish in this order was for a friend")
    if load_cart(session, user, lock=True).items:
        if not replace_cart:
            raise DomainError("CART_NOT_EMPTY", "Your cart already has food in it")
        empty_cart(session, user)
    for item in own_items:
        add_item(session, user, item.dish_id, item.quantity)
    return view(session, user)
