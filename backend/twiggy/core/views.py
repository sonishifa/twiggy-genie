"""Response models shared by the REST API and the MCP server."""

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


class CartView(BaseModel):
    restaurant: RestaurantView | None
    items: list[CartLine]
    total: int
    eta_minutes: int | None
    warnings: list[str]
