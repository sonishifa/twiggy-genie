from fastapi import APIRouter
from pydantic import BaseModel

from twiggy.api.deps import CurrentUser, SessionDep
from twiggy.core import orders
from twiggy.core.views import OrderView, PlaceResult, Preview

router = APIRouter(prefix="/api/orders", tags=["orders"])


class PreviewRequest(BaseModel):
    max_total: int | None = None


class PlaceRequest(BaseModel):
    confirmation_id: str


@router.post("/preview")
def preview_order(body: PreviewRequest, user: CurrentUser, session: SessionDep) -> Preview:
    return orders.preview(session, user, body.max_total)


@router.post("")
def place_order(body: PlaceRequest, user: CurrentUser, session: SessionDep) -> PlaceResult:
    return orders.place(session, user, body.confirmation_id)


@router.get("")
def list_recent_orders(user: CurrentUser, session: SessionDep) -> list[OrderView]:
    return orders.recent(session, user)


@router.get("/{order_id}")
def track_order(order_id: str, user: CurrentUser, session: SessionDep) -> OrderView:
    return orders.track(session, user, order_id)


@router.post("/{order_id}/cancel")
def cancel_order(order_id: str, user: CurrentUser, session: SessionDep) -> OrderView:
    return orders.cancel(session, user, order_id)
