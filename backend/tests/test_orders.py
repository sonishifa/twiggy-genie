from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from twiggy.core.accounts import ProfileData, create_user
from twiggy.core.cart import add_item, set_quantity, view
from twiggy.core.errors import DomainError
from twiggy.core.orders import place, preview, recent, track
from twiggy.models import Diet, Dish, Order, Restaurant, User

DISH = "D0001"
NUT_DISH = "D0003"


@pytest.fixture
def shopper(db, make_user):
    user = make_user(budget=5000)
    add_item(db, user, DISH)
    return user


def order_count(db):
    return db.scalar(select(func.count()).select_from(Order))


def assert_refused(db, code, action):
    with pytest.raises(DomainError) as error:
        action()
    assert error.value.code == code
    assert order_count(db) == 0


def test_a_confirmed_preview_becomes_an_order(db, shopper):
    shown = preview(db, shopper)
    result = place(db, shopper, shown.confirmation_id)
    assert result.status == "PLACED"
    assert result.order and result.order.total == shown.cart.total == 343
    assert result.order.address == "12 Test Street"
    assert view(db, shopper).items == []


def test_an_empty_cart_cannot_be_previewed(db, make_user):
    assert_refused(db, "EMPTY_CART", lambda: preview(db, make_user()))


def test_a_made_up_confirmation_is_refused(db, shopper):
    assert_refused(db, "CONFIRMATION_INVALID", lambda: place(db, shopper, "yes"))


def test_a_confirmation_belongs_to_one_user(db, shopper, make_user):
    stranger = make_user()
    add_item(db, stranger, DISH)
    confirmation_id = preview(db, shopper).confirmation_id
    assert_refused(db, "CONFIRMATION_INVALID", lambda: place(db, stranger, confirmation_id))


def test_a_confirmation_lasts_ten_minutes(db, shopper, clock):
    confirmation_id = preview(db, shopper).confirmation_id
    clock.advance(minutes=10)
    assert_refused(db, "CONFIRMATION_EXPIRED", lambda: place(db, shopper, confirmation_id))


def test_a_confirmation_works_once(db, shopper):
    confirmation_id = preview(db, shopper).confirmation_id
    place(db, shopper, confirmation_id)
    add_item(db, shopper, DISH)
    with pytest.raises(DomainError) as error:
        place(db, shopper, confirmation_id)
    assert error.value.code == "CONFIRMATION_USED"
    assert order_count(db) == 1


def change_quantity(db, user):
    set_quantity(db, user, DISH, 2)


def change_price(db, user):
    db.get(Dish, DISH).price += 1


def change_address(db, user):
    user.profile.address = "221B Baker Street"


@pytest.mark.parametrize("change", [change_quantity, change_price, change_address])
def test_changes_after_the_preview_need_a_new_one(db, shopper, change):
    confirmation_id = preview(db, shopper).confirmation_id
    change(db, shopper)
    db.flush()
    assert_refused(db, "CART_CHANGED", lambda: place(db, shopper, confirmation_id))


def test_a_restaurant_that_closes_after_the_preview(db, shopper):
    confirmation_id = preview(db, shopper).confirmation_id
    db.get(Restaurant, "R001").is_open = False
    db.flush()
    assert_refused(db, "RESTAURANT_CLOSED", lambda: place(db, shopper, confirmation_id))


def test_an_allergy_added_after_carting_blocks_preview_and_place(db, make_user):
    user = make_user()
    add_item(db, user, NUT_DISH)
    confirmation_id = preview(db, user).confirmation_id
    user.profile.allergens = ["tree_nut"]
    db.flush()
    for action in (lambda: preview(db, user), lambda: place(db, user, confirmation_id)):
        with pytest.raises(DomainError, match="Rava Upma") as error:
            action()
        assert error.value.code == "ALLERGEN_CONFLICT"
    assert order_count(db) == 0


def test_an_allergy_mentioned_after_carting_blocks_the_preview(db, make_user):
    user = make_user()
    add_item(db, user, NUT_DISH)
    assert_refused(db, "ALLERGEN_CONFLICT", lambda: preview(db, user, avoid_allergens=["nuts"]))


def test_exactly_2000_needs_one_confirmation(db, shopper):
    db.get(Dish, DISH).price = 2000
    db.flush()
    shown = preview(db, shopper)
    assert not shown.requires_second_confirmation
    assert place(db, shopper, shown.confirmation_id).status == "PLACED"


def test_above_2000_needs_two_confirmations(db, shopper):
    db.get(Dish, DISH).price = 2001
    db.flush()
    shown = preview(db, shopper)
    assert shown.requires_second_confirmation

    first = place(db, shopper, shown.confirmation_id)
    assert (first.status, first.order) == ("SECOND_CONFIRMATION_REQUIRED", None)
    assert first.confirmation_id
    assert_refused(db, "CONFIRMATION_USED", lambda: place(db, shopper, shown.confirmation_id))

    assert place(db, shopper, first.confirmation_id).status == "PLACED"
    assert order_count(db) == 1


def test_the_spending_limit_for_one_request(db, shopper):
    db.get(Dish, DISH).price = 301
    db.flush()
    assert_refused(db, "OVER_MAX_TOTAL", lambda: preview(db, shopper, max_total=300))
    assert preview(db, shopper, max_total=301).confirmation_id


def test_the_usual_budget_only_warns(db, make_user):
    user = make_user(budget=100)
    add_item(db, user, DISH)
    shown = preview(db, user)
    assert any("₹100" in warning for warning in shown.cart.warnings)
    assert place(db, user, shown.confirmation_id).status == "PLACED"


def test_orders_are_private(db, shopper, make_user):
    order = place(db, shopper, preview(db, shopper).confirmation_id).order
    assert order
    stranger = make_user()
    with pytest.raises(DomainError) as error:
        track(db, stranger, order.id)
    assert error.value.code == "NOT_FOUND"
    assert recent(db, stranger) == []
    assert [item.id for item in recent(db, shopper)] == [order.id]


def test_simultaneous_confirmations_create_one_order(engine):
    with Session(engine) as session, session.begin():
        profile = ProfileData(address="12 Test Street", city="Bengaluru", diet=Diet.NONVEG)
        user = create_user(session, **profile.model_dump())
        user_id = user.id
        add_item(session, user, DISH)
        confirmation_id = preview(session, user).confirmation_id
    start = Barrier(2)

    def confirm(_):
        with Session(engine) as session:
            user = session.get_one(User, user_id)
            start.wait()
            try:
                with session.begin_nested():
                    status = place(session, user, confirmation_id).status
                session.commit()
                return status
            except DomainError as error:
                return error.code

    try:
        with ThreadPoolExecutor(2) as pool:
            outcomes = sorted(pool.map(confirm, range(2)))
        assert outcomes == ["CONFIRMATION_USED", "PLACED"]
        with Session(engine) as session:
            placed = select(func.count()).select_from(Order).where(Order.user_id == user_id)
            assert session.scalar(placed) == 1
    finally:
        with Session(engine) as session, session.begin():
            session.execute(delete(User).where(User.id == user_id))


def test_ordering_over_http(client, make_user, auth_headers):
    headers = auth_headers(make_user())
    client.post("/api/cart/items", json={"dish_id": DISH}, headers=headers)
    shown = client.post("/api/orders/preview", json={}, headers=headers).json()
    body = {"confirmation_id": shown["confirmation_id"]}
    placed = client.post("/api/orders", json=body, headers=headers).json()
    order_url = f"/api/orders/{placed['order']['id']}"

    assert client.get(order_url, headers=headers).json()["status"] == "PLACED"
    assert len(client.get("/api/orders", headers=headers).json()) == 1
    cancelled = client.post(f"{order_url}/cancel", headers=headers)
    assert cancelled.json()["status"] == "CANCELLED"
