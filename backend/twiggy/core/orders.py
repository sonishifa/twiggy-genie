import hashlib
import json
import secrets
from collections.abc import Sequence
from datetime import timedelta
from uuid import UUID

from sqlalchemy import Select, func, select, update
from sqlalchemy.orm import Session, joinedload, selectinload

from twiggy.core import clock, lifecycle
from twiggy.core.cart import cart_view, check_line, load_cart
from twiggy.core.checks import passed_checks
from twiggy.core.errors import DomainError
from twiggy.core.groups import close_groups
from twiggy.core.views import (
    OrderEventView,
    OrderItemView,
    OrderUpdate,
    OrderView,
    PlaceResult,
    Preview,
)
from twiggy.db import run_after_commit
from twiggy.models import (
    Cart,
    Confirmation,
    Order,
    OrderEvent,
    OrderItem,
    OrderStatus,
    Profile,
    User,
)

SECOND_CONFIRMATION_ABOVE = 2000
CONFIRMATION_LIFETIME = timedelta(minutes=10)
RECENT_ORDERS = 20
_ORDER_DETAILS = (
    joinedload(Order.restaurant),
    selectinload(Order.items),
    selectinload(Order.events),
)


def preview(
    session: Session,
    user: User,
    max_total: int | None = None,
    avoid_allergens: Sequence[str] = (),
) -> Preview:
    cart = load_cart(session, user)
    _check_cart(cart, user.profile, avoid_allergens)
    shown = cart_view(cart, user.profile)
    if max_total is not None and shown.total > max_total:
        raise DomainError(
            "OVER_MAX_TOTAL", f"The total of ₹{shown.total} is over the limit of ₹{max_total}"
        )
    confirmation = _create_confirmation(session, user, cart, shown.total)
    return Preview(
        confirmation_id=confirmation.id,
        expires_at=confirmation.expires_at,
        requires_second_confirmation=shown.total > SECOND_CONFIRMATION_ABOVE,
        address=user.profile.address,
        cart=shown,
        checks=passed_checks(cart, user.profile, shown.total, max_total, avoid_allergens),
    )


def place(session: Session, user: User, confirmation_id: str) -> PlaceResult:
    cart = load_cart(session, user, lock=True)
    confirmation = _use_confirmation(session, user, confirmation_id)
    if confirmation.cart_fingerprint != _fingerprint(cart, user.profile):
        raise DomainError(
            "CART_CHANGED", "The cart, prices or address changed. Preview the order again."
        )
    _check_cart(cart, user.profile)

    if confirmation.total > SECOND_CONFIRMATION_ABOVE and not confirmation.is_second:
        second = _create_confirmation(session, user, cart, confirmation.total, is_second=True)
        return PlaceResult(
            status="SECOND_CONFIRMATION_REQUIRED",
            message=(
                f"Nothing is ordered yet. ₹{confirmation.total} is above "
                f"₹{SECOND_CONFIRMATION_ABOVE}, so ask the user to confirm again, "
                "then place the order with this new confirmation id."
            ),
            confirmation_id=second.id,
        )

    order = _create_order(session, user, cart, confirmation.total)
    run_after_commit(session, lambda: lifecycle.ticker.ensure_running())
    return PlaceResult(
        status="PLACED", message=f"Order {order.id} is placed", order=order_view(order)
    )


def track(session: Session, user: User, order_id: str | None = None) -> OrderView:
    """The given order, or the user's latest one."""
    return order_view(load_current_order(session, user, order_id))


def recent(session: Session, user: User, limit: int = RECENT_ORDERS) -> list[OrderView]:
    orders = session.scalars(_orders_of(user).limit(limit).with_for_update(of=Order)).all()
    now = clock.utc_now()
    for order in orders:
        lifecycle.advance(order, now)
    return [order_view(order) for order in orders]


def latest_update_id(session: Session, user_id: UUID) -> int:
    newest = select(func.max(OrderEvent.id)).join(Order).where(Order.user_id == user_id)
    return session.scalar(newest) or 0


def updates_after(session: Session, user_id: UUID, update_id: int) -> list[OrderUpdate]:
    """Status changes the user has not seen yet, oldest first."""
    rows = session.execute(
        select(OrderEvent, Order)
        .join(Order)
        .where(Order.user_id == user_id, OrderEvent.id > update_id)
        .order_by(OrderEvent.id)
        .options(*_ORDER_DETAILS)
    )
    return [
        OrderUpdate(id=event.id, status=event.status, order=order_view(order))
        for event, order in rows
    ]


def cancel(session: Session, user: User, order_id: str) -> OrderView:
    order = load_current_order(session, user, order_id)
    if order.status not in lifecycle.CANCELLABLE_STATUSES:
        raise DomainError(
            "NOT_CANCELLABLE", f"This order is {order.status} and can no longer be cancelled"
        )
    lifecycle.record(order, OrderStatus.CANCELLED, clock.utc_now())
    session.flush()
    return order_view(order)


def _check_cart(cart: Cart, profile: Profile, avoid_allergens: Sequence[str] = ()) -> None:
    if not cart.items:
        raise DomainError("EMPTY_CART", "The cart is empty")
    for item in cart.items:
        check_line(item, profile, avoid_allergens)


def _fingerprint(cart: Cart, profile: Profile) -> str:
    """Changes whenever anything the user agreed to in the preview changes."""
    agreed = {
        "items": [
            (item.dish_id, str(item.member_id), item.quantity, item.dish.price)
            for item in cart.items
        ],
        "deliver_to": (profile.address, profile.city, profile.lat, profile.lng),
    }
    return hashlib.sha256(json.dumps(agreed).encode()).hexdigest()


def _create_confirmation(
    session: Session, user: User, cart: Cart, total: int, is_second: bool = False
) -> Confirmation:
    confirmation = Confirmation(
        id=secrets.token_urlsafe(16),
        user_id=user.id,
        cart_fingerprint=_fingerprint(cart, user.profile),
        total=total,
        is_second=is_second,
        expires_at=clock.utc_now() + CONFIRMATION_LIFETIME,
    )
    session.add(confirmation)
    session.flush()
    return confirmation


def _use_confirmation(session: Session, user: User, confirmation_id: str) -> Confirmation:
    """Mark a confirmation used in one statement, so it can only succeed once."""
    now = clock.utc_now()
    belongs_to_user = (Confirmation.id == confirmation_id, Confirmation.user_id == user.id)
    confirmation = session.scalar(
        update(Confirmation)
        .where(*belongs_to_user, Confirmation.used_at.is_(None), Confirmation.expires_at > now)
        .values(used_at=now)
        .returning(Confirmation)
    )
    if confirmation:
        return confirmation

    rejected = session.scalar(select(Confirmation).where(*belongs_to_user))
    if rejected is None:
        raise DomainError(
            "CONFIRMATION_INVALID", "Use the confirmation id returned by the order preview"
        )
    if rejected.used_at:
        raise DomainError("CONFIRMATION_USED", "This confirmation was already used")
    raise DomainError("CONFIRMATION_EXPIRED", "This confirmation expired. Preview the order again.")


def _create_order(session: Session, user: User, cart: Cart, total: int) -> Order:
    assert cart.restaurant is not None
    now = clock.utc_now()
    order = Order(
        id=f"TW{secrets.token_hex(5).upper()}",
        user_id=user.id,
        restaurant=cart.restaurant,
        total=total,
        address=user.profile.address,
        lat=user.profile.lat,
        lng=user.profile.lng,
        eta_minutes=cart_view(cart, user.profile).eta_minutes,
        placed_at=now,
        items=[
            OrderItem(
                dish_id=item.dish_id,
                name=item.dish.name,
                price=item.dish.price,
                quantity=item.quantity,
                member_name=item.member.name if item.member else None,
            )
            for item in cart.items
        ],
    )
    session.add(order)
    lifecycle.record(order, OrderStatus.PLACED, now)
    cart.items.clear()
    cart.restaurant = None
    close_groups(session, user)
    session.flush()
    return order


def _orders_of(user: User) -> Select[Order]:
    return (
        select(Order)
        .where(Order.user_id == user.id)
        .order_by(Order.placed_at.desc())
        .options(*_ORDER_DETAILS)
    )


def load_current_order(session: Session, user: User, order_id: str | None) -> Order:
    query = _orders_of(user).limit(1).with_for_update(of=Order)
    if order_id is not None:
        query = query.where(Order.id == order_id)
    order = session.scalar(query)
    if order is None:
        raise DomainError("NOT_FOUND", "No such order" if order_id else "There are no orders yet")
    lifecycle.advance(order, clock.utc_now())
    session.flush()
    return order


def order_view(order: Order) -> OrderView:
    return OrderView(
        id=order.id,
        status=order.status,
        can_cancel=order.status in lifecycle.CANCELLABLE_STATUSES,
        restaurant_name=order.restaurant.name,
        items=[OrderItemView.model_validate(item) for item in order.items],
        total=order.total,
        address=order.address,
        eta_minutes=order.eta_minutes,
        placed_at=order.placed_at,
        events=[OrderEventView.model_validate(event) for event in order.events],
    )
