from threading import Event

import pytest

from twiggy.core.cart import add_item
from twiggy.core.errors import DomainError
from twiggy.core.lifecycle import Ticker, advance_active_orders
from twiggy.core.orders import cancel, place, preview, track

EVERY_STAGE = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]


@pytest.fixture
def customer(make_user):
    return make_user()


@pytest.fixture
def order(db, customer, clock):
    add_item(db, customer, "D0001")
    return place(db, customer, preview(db, customer).confirmation_id).order


@pytest.mark.parametrize(
    ("seconds", "status"),
    [
        (0, "PLACED"),
        (29, "PLACED"),
        (30, "ACCEPTED"),
        (59, "ACCEPTED"),
        (60, "PREPARING"),
        (119, "PREPARING"),
        (120, "OUT_FOR_DELIVERY"),
        (179, "OUT_FOR_DELIVERY"),
        (180, "DELIVERED"),
    ],
)
def test_stage_boundaries(db, customer, order, clock, seconds, status):
    clock.advance(seconds=seconds)
    assert track(db, customer, order.id).status == status


def test_a_late_read_records_every_stage_at_its_real_time(db, customer, order, clock):
    placed_at = clock.now
    clock.advance(hours=3)
    events = track(db, customer).events
    assert [event.status for event in events] == EVERY_STAGE
    assert [(event.occurred_at - placed_at).seconds for event in events] == [0, 30, 60, 120, 180]


@pytest.mark.parametrize("seconds", [0, 59])
def test_cancelling_before_preparation(db, customer, order, clock, seconds):
    clock.advance(seconds=seconds)
    assert cancel(db, customer, order.id).status == "CANCELLED"
    clock.advance(hours=1)
    assert track(db, customer, order.id).status == "CANCELLED"


@pytest.mark.parametrize("seconds", [60, 120, 180])
def test_cancelling_too_late(db, customer, order, clock, seconds):
    clock.advance(seconds=seconds)
    with pytest.raises(DomainError) as error:
        cancel(db, customer, order.id)
    assert error.value.code == "NOT_CANCELLABLE"


def test_tracking_without_any_order(db, customer):
    with pytest.raises(DomainError) as error:
        track(db, customer)
    assert error.value.code == "NOT_FOUND"


def test_background_pass_advances_orders_and_counts_the_active_ones(db, customer, order, clock):
    clock.advance(seconds=60)
    assert advance_active_orders(db) == 1
    clock.advance(seconds=120)
    assert advance_active_orders(db) == 0
    assert [event.status for event in track(db, customer, order.id).events] == EVERY_STAGE


def test_ticker_stops_when_nothing_is_active_and_can_restart():
    remaining = iter([2, 1, 0, 0])
    finished_run = Event()

    def tick():
        active = next(remaining)
        if active == 0:
            finished_run.set()
        return active

    ticker = Ticker(tick, interval=0.001)
    for _ in range(2):
        finished_run.clear()
        ticker.ensure_running()
        assert finished_run.wait(2)
        ticker.join(2)
        assert not ticker.is_running
    assert next(remaining, None) is None


def test_ticker_survives_a_failing_pass():
    results = iter([RuntimeError("database is briefly away"), 0])
    done = Event()

    def tick():
        result = next(results)
        if isinstance(result, Exception):
            raise result
        done.set()
        return result

    Ticker(tick, interval=0.001).ensure_running()
    assert done.wait(2)
