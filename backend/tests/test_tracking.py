import pytest

from twiggy.core.accounts import Location, update_profile
from twiggy.core.cart import add_item
from twiggy.core.errors import DomainError
from twiggy.core.orders import cancel, place, preview
from twiggy.core.tracking import follow

ROAD = [[12.93, 77.61], [12.95, 77.6], [12.968, 77.5871]]


@pytest.fixture
def customer(make_user):
    return make_user()


@pytest.fixture
def order(db, customer, clock):
    add_item(db, customer, "D0001")
    return place(db, customer, preview(db, customer).confirmation_id).order


def test_steps_follow_the_order_statuses(db, customer, order, clock):
    placed_at = clock.now
    delivery = follow(db, customer, order.id)
    assert [(step.name, (step.starts_at - placed_at).seconds) for step in delivery.steps] == [
        ("PLACED", 0),
        ("ACCEPTED", 30),
        ("PREPARING", 60),
        ("RIDER_AT_RESTAURANT", 90),
        ("PICKED_UP", 120),
        ("ON_THE_WAY", 130),
        ("DELIVERED", 180),
    ]
    assert delivery.now == placed_at


def test_the_route_follows_roads_and_is_asked_for_once(db, customer, order, maps):
    maps.route.side_effect = None
    maps.route.return_value = ROAD
    first = follow(db, customer, order.id)
    second = follow(db, customer, order.id)
    assert first.route == second.route == [tuple(point) for point in ROAD]
    assert first.follows_roads
    assert maps.route.call_count == 1


def test_without_the_road_service_the_route_is_a_straight_line(db, customer, order, maps):
    delivery = follow(db, customer, order.id)
    assert delivery.route == [delivery.restaurant, delivery.destination]
    assert not delivery.follows_roads
    maps.route.side_effect = None
    maps.route.return_value = ROAD
    assert follow(db, customer, order.id).follows_roads


def test_the_destination_stays_where_the_order_was_sent(db, customer, order):
    before = follow(db, customer, order.id).destination
    update_profile(db, customer, Location(address="9 Hill Road", city="Mumbai"))
    assert follow(db, customer, order.id).destination == before == (12.968, 77.5871)


def test_a_cancelled_order_has_no_route(db, customer, order, maps):
    cancel(db, customer, order.id)
    delivery = follow(db, customer, order.id)
    assert delivery.order.status == "CANCELLED"
    assert delivery.route == []
    assert not maps.route.called


def test_only_the_owner_can_follow_an_order(db, make_user, order):
    with pytest.raises(DomainError) as refused:
        follow(db, make_user(), order.id)
    assert refused.value.code == "NOT_FOUND"


def test_tracking_over_http(client, customer, order, auth_headers):
    reply = client.get(f"/api/orders/{order.id}/tracking", headers=auth_headers(customer))
    assert reply.status_code == 200
    assert reply.json()["order"]["id"] == order.id
