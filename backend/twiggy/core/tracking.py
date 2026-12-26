"""What the live map needs. The rider is simulated, so every step's time is known early."""

from datetime import datetime, timedelta
from enum import StrEnum

from pydantic import BaseModel
from sqlalchemy.orm import Session

from twiggy.core import clock
from twiggy.core.cities import CITY_CENTRES, Coordinates
from twiggy.core.lifecycle import stage_starts
from twiggy.core.maps import road_between
from twiggy.core.orders import load_current_order, order_view
from twiggy.core.views import OrderView
from twiggy.models import Order, OrderStatus, User


class Step(StrEnum):
    """The order statuses, with what the rider does in between."""

    PLACED = "PLACED"
    ACCEPTED = "ACCEPTED"
    PREPARING = "PREPARING"
    RIDER_AT_RESTAURANT = "RIDER_AT_RESTAURANT"
    PICKED_UP = "PICKED_UP"
    ON_THE_WAY = "ON_THE_WAY"
    DELIVERED = "DELIVERED"


class DeliveryStep(BaseModel):
    name: Step
    starts_at: datetime


class Delivery(BaseModel):
    order: OrderView
    steps: list[DeliveryStep]
    # The server's time, as the clock on someone's phone may be wrong.
    now: datetime
    restaurant: Coordinates
    destination: Coordinates
    route: list[Coordinates]
    follows_roads: bool


def follow(session: Session, user: User, order_id: str) -> Delivery:
    order = load_current_order(session, user, order_id)
    restaurant = (order.restaurant.lat, order.restaurant.lng)
    destination = _destination(order)
    is_cancelled = order.status == OrderStatus.CANCELLED
    if order.route is None and not is_cancelled:
        order.route = road_between(restaurant, destination)
    road = [(lat, lng) for lat, lng in order.route or []]
    return Delivery(
        order=order_view(order),
        steps=_steps(order.placed_at),
        now=clock.utc_now(),
        restaurant=restaurant,
        destination=destination,
        route=[] if is_cancelled else road or [restaurant, destination],
        follows_roads=bool(road),
    )


def _destination(order: Order) -> Coordinates:
    if order.lat is None or order.lng is None:
        return CITY_CENTRES[order.restaurant.city]
    return order.lat, order.lng


def _steps(placed_at: datetime) -> list[DeliveryStep]:
    starts = dict(stage_starts())
    preparing, picked_up = starts[OrderStatus.PREPARING], starts[OrderStatus.OUT_FOR_DELIVERY]
    delivered = starts[OrderStatus.DELIVERED]
    after_placing = {
        Step.PLACED: timedelta(),
        Step.ACCEPTED: starts[OrderStatus.ACCEPTED],
        Step.PREPARING: preparing,
        Step.RIDER_AT_RESTAURANT: (preparing + picked_up) / 2,
        Step.PICKED_UP: picked_up,
        Step.ON_THE_WAY: picked_up + (delivered - picked_up) / 6,
        Step.DELIVERED: delivered,
    }
    return [
        DeliveryStep(name=step, starts_at=placed_at + after)
        for step, after in after_placing.items()
    ]
