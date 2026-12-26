import logging
import time
from collections.abc import Callable
from datetime import datetime, timedelta
from threading import Lock, Thread

from sqlalchemy import func, select
from sqlalchemy.orm import Session, object_session

from twiggy.config import get_settings
from twiggy.core import clock
from twiggy.core.order_feed import OrderFeed
from twiggy.db import get_engine, run_after_commit
from twiggy.models import Order, OrderEvent, OrderStatus

FINAL_STATUSES = {OrderStatus.DELIVERED, OrderStatus.CANCELLED}
CANCELLABLE_STATUSES = {OrderStatus.PLACED, OrderStatus.ACCEPTED}
TICK_SECONDS = 1

logger = logging.getLogger(__name__)


order_feed = OrderFeed()


def _stage_starts() -> list[tuple[OrderStatus, timedelta]]:
    """How long after placement each stage begins."""
    settings = get_settings()
    accepted = settings.placed_seconds
    preparing = accepted + settings.accepted_seconds
    out_for_delivery = preparing + settings.preparing_seconds
    delivered = out_for_delivery + settings.out_for_delivery_seconds
    return [
        (OrderStatus.ACCEPTED, timedelta(seconds=accepted)),
        (OrderStatus.PREPARING, timedelta(seconds=preparing)),
        (OrderStatus.OUT_FOR_DELIVERY, timedelta(seconds=out_for_delivery)),
        (OrderStatus.DELIVERED, timedelta(seconds=delivered)),
    ]


def record(order: Order, status: OrderStatus, occurred_at: datetime) -> None:
    """The only way an order changes status, so its owner is always told."""
    order.status = status
    order.events.append(OrderEvent(status=status, occurred_at=occurred_at))
    session = object_session(order)
    assert session is not None
    user_id = order.user_id
    run_after_commit(session, lambda: order_feed.notify(user_id))


def advance(order: Order, now: datetime) -> None:
    """Move an order through every stage it has reached."""
    if order.status in FINAL_STATUSES:
        return
    recorded = {event.status for event in order.events}
    for status, start in _stage_starts():
        if status not in recorded and order.placed_at + start <= now:
            record(order, status, order.placed_at + start)


def advance_active_orders(session: Session) -> int:
    """Advance unfinished orders and return how many are still unfinished."""
    is_active = Order.status.not_in(FINAL_STATUSES)
    for order in session.scalars(select(Order).where(is_active).with_for_update(skip_locked=True)):
        advance(order, clock.utc_now())
    session.flush()
    return session.scalar(select(func.count()).select_from(Order).where(is_active)) or 0


class Ticker:
    """Repeats a job in a thread until the job reports nothing left to do.

    Stopping when idle lets a serverless database go to sleep.
    """

    def __init__(self, tick: Callable[[], int], interval: float):
        self._tick = tick
        self._interval = interval
        self._lock = Lock()
        self._thread: Thread | None = None
        self._requested = False

    @property
    def is_running(self) -> bool:
        return self._thread is not None

    def ensure_running(self) -> None:
        with self._lock:
            self._requested = True
            if self._thread is None:
                self._thread = Thread(target=self._run, name="order-ticker", daemon=True)
                self._thread.start()

    def join(self, timeout: float) -> None:
        if thread := self._thread:
            thread.join(timeout)

    def _run(self) -> None:
        while True:
            with self._lock:
                self._requested = False
            try:
                remaining = self._tick()
            except Exception:
                logger.exception("Could not advance orders; trying again")
                remaining = 1
            with self._lock:
                if not remaining and not self._requested:
                    self._thread = None
                    return
            time.sleep(self._interval)


def _advance_in_transaction() -> int:
    with Session(get_engine()) as session, session.begin():
        return advance_active_orders(session)


ticker = Ticker(_advance_in_transaction, TICK_SECONDS)
