"""Response models shared by the REST API and the MCP server."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class RestaurantView(BaseModel):
    id: str
    name: str
    cuisine: str
    city: str
    rating: float
    is_open: bool
    open_hours: str
    summary: str


class DishView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    price: int
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    rating: float


class DishMatch(DishView):
    eta_minutes: int


class RestaurantMatch(RestaurantView):
    dishes: list[DishMatch]


class SearchResult(BaseModel):
    restaurants: list[RestaurantMatch]
    eliminated_by: str | None
    warnings: list[str]


class MenuDish(DishMatch):
    allowed: bool
    blocked_reasons: list[str]


class Menu(BaseModel):
    restaurant: RestaurantView
    dishes: list[MenuDish]
    warnings: list[str]


class CartLine(BaseModel):
    dish_id: str
    name: str
    price: int
    quantity: int
    subtotal: int
    member_id: UUID | None = None
    member_name: str | None = None


class CartView(BaseModel):
    restaurant: RestaurantView | None
    items: list[CartLine]
    total: int
    eta_minutes: int | None
    warnings: list[str]


class OrderItemView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dish_id: str
    name: str
    price: int
    quantity: int
    member_name: str | None = None


class OrderEventView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    status: str
    occurred_at: datetime


class OrderView(BaseModel):
    id: str
    status: str
    can_cancel: bool
    restaurant_name: str
    items: list[OrderItemView]
    total: int
    address: str
    eta_minutes: int
    placed_at: datetime
    events: list[OrderEventView]


class OrderUpdate(BaseModel):
    id: int
    status: str
    order: OrderView


class UsualDish(BaseModel):
    dish_id: str
    name: str
    restaurant_name: str
    price: int
    times_ordered: int
    blocked_reason: str | None


class SuggestedDish(BaseModel):
    dish_id: str
    name: str
    restaurant_name: str
    price: int
    eta_minutes: int


class PickedDish(SuggestedDish):
    """A new dish, with the past one that it is most like."""

    because_of: str


class PastOrders(BaseModel):
    usual: list[UsualDish]
    picked_for_you: list[PickedDish]
    orders: list[OrderView]


class Preview(BaseModel):
    confirmation_id: str
    expires_at: datetime
    requires_second_confirmation: bool
    address: str
    cart: CartView
    # Limits this order was found to respect, such as "No peanut".
    checks: list[str]


class PlaceResult(BaseModel):
    status: Literal["PLACED", "SECOND_CONFIRMATION_REQUIRED"]
    message: str
    order: OrderView | None = None
    confirmation_id: str | None = None


class GroupInvite(BaseModel):
    code: str
    expires_at: datetime


class GroupSummary(BaseModel):
    host_name: str
    restaurant_name: str | None
    is_open: bool


class GroupLine(BaseModel):
    dish_id: str
    name: str
    quantity: int
    subtotal: int
    member_name: str | None
    is_mine: bool


class GroupTable(GroupSummary):
    items: list[GroupLine]
    total: int
