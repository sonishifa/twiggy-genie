import json
from contextlib import contextmanager

import httpx2
import pytest

from twiggy.core.lifecycle import order_feed

DISH = "D0001"


class Shopper:
    def __init__(self, url, token):
        self.headers = {"Authorization": f"Bearer {token}"}
        self.http = httpx2.Client(base_url=url, headers=self.headers, timeout=5)

    def order(self):
        self.http.post("/api/cart/items", json={"dish_id": DISH}).raise_for_status()
        confirmation = self.http.post("/api/orders/preview", json={}).json()
        body = {"confirmation_id": confirmation["confirmation_id"]}
        return self.http.post("/api/orders", json=body).json()["order"]["id"]

    def track(self, order_id):
        return self.http.get(f"/api/orders/{order_id}").json()

    @contextmanager
    def events(self, last_event_id=None):
        headers = {"Last-Event-ID": last_event_id} if last_event_id else {}
        with self.http.stream("GET", "/api/orders/events", headers=headers) as response:
            assert response.status_code == 200
            events = read(response.iter_lines())
            self.connected_at = next(events)
            yield events


def read(lines):
    """Yield where the stream starts, then (id, status, order) for each update."""
    fields = {}
    for line in lines:
        name, _, value = line.partition(": ")
        fields[name] = value
        if line or "event" not in fields:
            continue
        if fields["event"] == "connected":
            yield fields["id"]
        else:
            data = json.loads(fields["data"])
            yield fields["id"], data["status"], data["order"]
        fields = {}


@pytest.fixture
def shopper(live_server, eval_token):
    return lambda: Shopper(live_server, eval_token())


def take(events, count):
    return [next(events) for _ in range(count)]


def test_each_status_arrives_once_and_in_order(shopper, clock):
    user = shopper()
    with user.events() as events:
        order_id = user.order()
        assert next(events)[1] == "PLACED"
        clock.advance(seconds=30)
        user.track(order_id)
        user.track(order_id)
        assert next(events)[1] == "ACCEPTED"
        clock.advance(seconds=150)
        user.track(order_id)
        later = take(events, 3)
        assert [status for _, status, _ in later] == ["PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
        assert later[-1][2]["id"] == order_id


def test_reconnecting_resumes_after_the_last_event_seen(shopper, clock):
    user = shopper()
    with user.events() as events:
        order_id = user.order()
        last_id, _, _ = next(events)
    clock.advance(seconds=60)
    user.track(order_id)
    with user.events(last_id) as events:
        assert [status for _, status, _ in take(events, 2)] == ["ACCEPTED", "PREPARING"]


def test_a_connection_lost_before_any_update_can_still_resume(shopper):
    user = shopper()
    with user.events():
        pass
    order_id = user.order()
    with user.events(user.connected_at) as events:
        assert next(events)[2]["id"] == order_id


def test_a_new_connection_does_not_replay_old_orders(shopper):
    user = shopper()
    user.order()
    with user.events() as events:
        second = user.order()
        assert next(events)[2]["id"] == second


def test_users_only_receive_their_own_events(shopper):
    user, stranger = shopper(), shopper()
    with user.events() as events:
        stranger.order()
        mine = user.order()
        user.http.post(f"/api/orders/{mine}/cancel")
        assert [(status, order["id"]) for _, status, order in take(events, 2)] == [
            ("PLACED", mine),
            ("CANCELLED", mine),
        ]


def test_a_closed_connection_is_forgotten(shopper):
    user = shopper()
    with user.events():
        assert order_feed.listener_count == 1
    user.order()
    for _ in range(100):
        if order_feed.listener_count == 0:
            return
        user.http.get("/healthz")
    raise AssertionError("The listener is still registered")
