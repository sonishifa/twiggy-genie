from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel

from twiggy.api.deps import CurrentUser, SessionDep
from twiggy.core import cart
from twiggy.core.views import CartView

router = APIRouter(prefix="/api/cart", tags=["cart"])


class NewItem(BaseModel):
    dish_id: str
    quantity: int = 1
    replace_cart: bool = False


class QuantityChange(BaseModel):
    quantity: int
    member_id: UUID | None = None


@router.get("")
def read_cart(user: CurrentUser, session: SessionDep) -> CartView:
    return cart.view(session, user)


@router.post("/items")
def add_item(body: NewItem, user: CurrentUser, session: SessionDep) -> CartView:
    return cart.add_item(session, user, body.dish_id, body.quantity, body.replace_cart)


@router.put("/items/{dish_id}")
def change_quantity(
    dish_id: str, body: QuantityChange, user: CurrentUser, session: SessionDep
) -> CartView:
    return cart.set_quantity(session, user, dish_id, body.quantity, body.member_id)
