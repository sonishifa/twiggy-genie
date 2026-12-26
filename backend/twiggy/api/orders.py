from asyncio import timeout
from collections.abc import AsyncIterator
from typing import Annotated
from uuid import UUID

from anyio.to_thread import run_sync
from fastapi import APIRouter, Header
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from twiggy.api.deps import AnyUser, CurrentUser, SessionDep, StreamingUser
from twiggy.api.streaming import event_stream
from twiggy.core import orders
from twiggy.core.lifecycle import order_feed
from twiggy.core.reorder import reorder
from twiggy.core.tracking import Delivery, follow
from twiggy.core.views import CartView, OrderUpdate, OrderView, PlaceResult, Preview
from twiggy.db import get_engine

router = APIRouter(prefix="/api/orders", tags=["orders"])

KEEP_ALIVE_SECONDS = 15


class PreviewRequest(BaseModel):
    max_total: int | None = None


class PlaceRequest(BaseModel):
    confirmation_id: str


class ReorderRequest(BaseModel):
    replace_cart: bool = False


@router.post("/preview")
def preview_order(body: PreviewRequest, user: CurrentUser, session: SessionDep) -> Preview:
    return orders.preview(session, user, body.max_total)


@router.post("")
def place_order(body: PlaceRequest, user: CurrentUser, session: SessionDep) -> PlaceResult:
    return orders.place(session, user, body.confirmation_id)


@router.get("")
def list_recent_orders(user: AnyUser, session: SessionDep) -> list[OrderView]:
    return orders.recent(session, user)


@router.get("/events")
async def follow_orders(
    user: StreamingUser, last_event_id: Annotated[int | None, Header()] = None
) -> StreamingResponse:
    """Stream status changes as they happen, or from the last one the client saw."""
    return event_stream(_order_updates(user.id, last_event_id))


async def _order_updates(user_id: UUID, last_id: int | None) -> AsyncIterator[str]:
    with order_feed.listen(user_id) as changed:
        if last_id is None:
            last_id = await run_sync(_latest_update_id, user_id)
        yield f"id: {last_id}\nevent: connected\ndata: {{}}\n\n"
        while True:
            changed.clear()
            for update in await run_sync(_updates_after, user_id, last_id):
                last_id = update.id
                yield f"id: {update.id}\nevent: order_update\ndata: {update.model_dump_json()}\n\n"
            try:
                async with timeout(KEEP_ALIVE_SECONDS):
                    await changed.wait()
            except TimeoutError:
                yield ": keep-alive\n\n"


def _latest_update_id(user_id: UUID) -> int:
    with Session(get_engine()) as session:
        return orders.latest_update_id(session, user_id)


def _updates_after(user_id: UUID, update_id: int) -> list[OrderUpdate]:
    with Session(get_engine()) as session:
        return orders.updates_after(session, user_id, update_id)


@router.get("/{order_id}")
def track_order(order_id: str, user: CurrentUser, session: SessionDep) -> OrderView:
    return orders.track(session, user, order_id)


@router.get("/{order_id}/tracking")
def follow_delivery(order_id: str, user: CurrentUser, session: SessionDep) -> Delivery:
    return follow(session, user, order_id)


@router.post("/{order_id}/cancel")
def cancel_order(order_id: str, user: CurrentUser, session: SessionDep) -> OrderView:
    return orders.cancel(session, user, order_id)


@router.post("/{order_id}/reorder")
def order_again(
    order_id: str, body: ReorderRequest, user: CurrentUser, session: SessionDep
) -> CartView:
    """Fill the cart with a past order's dishes. Nothing is ordered yet."""
    return reorder(session, user, order_id, body.replace_cart)
