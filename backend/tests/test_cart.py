import pytest
from sqlalchemy import select

from tests.conftest import count_queries
from twiggy.core.cart import add_item, set_quantity, view
from twiggy.core.errors import DomainError
from twiggy.models import Dish, Restaurant

VEG_DISH = "D0001"
NONVEG_DISH = "D0002"
NUT_DISH = "D0003"


def contents(cart):
    return {item.dish_id: item.quantity for item in cart.items}


def find_dish(db, *conditions):
    return db.scalars(select(Dish).join(Restaurant).where(*conditions).order_by(Dish.id)).first()


@pytest.fixture
def closed_dish(db):
    return find_dish(db, Restaurant.city == "Bengaluru", ~Restaurant.is_open)


@pytest.fixture
def other_restaurant_dish(db):
    return find_dish(
        db, Restaurant.city == "Bengaluru", Restaurant.is_open, Restaurant.id != "R001"
    )


def test_adding_a_dish_shows_total_and_delivery_time(db, make_user):
    cart = add_item(db, make_user(), VEG_DISH, 2)
    assert contents(cart) == {VEG_DISH: 2}
    assert cart.total == 686
    assert cart.restaurant and cart.restaurant.id == "R001"


def test_adding_the_same_dish_again_adds_up(db, make_user):
    user = make_user()
    add_item(db, user, VEG_DISH, 2)
    assert contents(add_item(db, user, VEG_DISH, 3)) == {VEG_DISH: 5}


def test_delivery_time_follows_the_slowest_dish(db, make_user):
    user = make_user()
    fast = add_item(db, user, VEG_DISH).eta_minutes
    assert fast
    assert add_item(db, user, NONVEG_DISH).eta_minutes == fast + 8


@pytest.mark.parametrize(
    ("profile", "dish_id", "code"),
    [
        ({"allergens": ["tree_nut"]}, NUT_DISH, "ALLERGEN_CONFLICT"),
        ({"diet": "veg"}, NONVEG_DISH, "DIET_CONFLICT"),
        ({"diet": "jain"}, NONVEG_DISH, "DIET_CONFLICT"),
        ({"city": "Mumbai"}, NONVEG_DISH, "WRONG_CITY"),
        ({}, "D9999", "NOT_FOUND"),
    ],
)
def test_refused_dishes_leave_the_cart_empty(db, make_user, profile, dish_id, code):
    user = make_user(**profile)
    with pytest.raises(DomainError) as error:
        add_item(db, user, dish_id)
    assert error.value.code == code
    assert view(db, user).items == []


def test_closed_restaurant_is_refused(db, make_user, closed_dish):
    user = make_user()
    with pytest.raises(DomainError) as error:
        add_item(db, user, closed_dish.id)
    assert error.value.code == "RESTAURANT_CLOSED"
    assert view(db, user).items == []


@pytest.mark.parametrize("quantity", [0, -1, 51, 1000])
def test_invalid_quantities_leave_the_cart_unchanged(db, make_user, quantity):
    user = make_user()
    add_item(db, user, VEG_DISH, 1)
    with pytest.raises(DomainError) as error:
        add_item(db, user, VEG_DISH, quantity)
    assert error.value.code == "INVALID_QUANTITY"
    assert contents(view(db, user)) == {VEG_DISH: 1}


def test_repeated_adds_cannot_exceed_the_limit(db, make_user):
    user = make_user()
    add_item(db, user, VEG_DISH, 50)
    with pytest.raises(DomainError) as error:
        add_item(db, user, VEG_DISH, 1)
    assert error.value.code == "INVALID_QUANTITY"
    assert contents(view(db, user)) == {VEG_DISH: 50}


def test_a_second_restaurant_needs_permission_to_replace(db, make_user, other_restaurant_dish):
    user = make_user()
    add_item(db, user, VEG_DISH)
    with pytest.raises(DomainError) as error:
        add_item(db, user, other_restaurant_dish.id)
    assert error.value.code == "CART_RESTAURANT_CONFLICT"
    assert contents(view(db, user)) == {VEG_DISH: 1}

    replaced = add_item(db, user, other_restaurant_dish.id, replace_cart=True)
    assert contents(replaced) == {other_restaurant_dish.id: 1}


def test_a_refused_replacement_keeps_the_old_cart(db, make_user, closed_dish):
    user = make_user()
    add_item(db, user, VEG_DISH)
    with pytest.raises(DomainError):
        add_item(db, user, closed_dish.id, replace_cart=True)
    assert contents(view(db, user)) == {VEG_DISH: 1}


def test_changing_and_removing_a_line(db, make_user, other_restaurant_dish):
    user = make_user()
    add_item(db, user, VEG_DISH)
    assert contents(set_quantity(db, user, VEG_DISH, 2)) == {VEG_DISH: 2}

    emptied = set_quantity(db, user, VEG_DISH, 0)
    assert (emptied.items, emptied.total, emptied.restaurant, emptied.eta_minutes) == (
        [],
        0,
        None,
        None,
    )
    assert contents(add_item(db, user, other_restaurant_dish.id)) == {other_restaurant_dish.id: 1}


@pytest.mark.parametrize(
    ("dish_id", "quantity", "code"),
    [
        (VEG_DISH, -1, "INVALID_QUANTITY"),
        (VEG_DISH, 51, "INVALID_QUANTITY"),
        (NONVEG_DISH, 1, "ITEM_NOT_IN_CART"),
    ],
)
def test_refused_changes_leave_the_cart_unchanged(db, make_user, dish_id, quantity, code):
    user = make_user()
    add_item(db, user, VEG_DISH)
    with pytest.raises(DomainError) as error:
        set_quantity(db, user, dish_id, quantity)
    assert error.value.code == code
    assert contents(view(db, user)) == {VEG_DISH: 1}


def test_carts_are_private(db, make_user):
    owner, stranger = make_user(), make_user()
    add_item(db, owner, VEG_DISH)
    assert view(db, stranger).items == []


def test_without_a_budget_there_is_no_budget_warning(db, make_user):
    user = make_user(budget=None)
    assert add_item(db, user, "D0001", quantity=10).warnings == []


def test_going_over_budget_warns(db, make_user):
    user = make_user(budget=500)
    assert add_item(db, user, VEG_DISH).warnings == []
    assert any("₹500" in warning for warning in add_item(db, user, VEG_DISH).warnings)


def test_a_dish_that_became_unsafe_is_flagged(db, make_user):
    user = make_user()
    add_item(db, user, NUT_DISH)
    user.profile.allergens = ["tree_nut"]
    assert any("Rava Upma" in warning for warning in view(db, user).warnings)


def test_viewing_does_not_query_per_item(db, make_user):
    user = make_user()
    for dish_id in (VEG_DISH, NONVEG_DISH, NUT_DISH):
        add_item(db, user, dish_id)
    db.expire_all()
    _ = user.profile.city
    with count_queries(db) as queries:
        view(db, user)
    assert len(queries) <= 2


def test_cart_over_http(client, make_user, auth_headers):
    headers = auth_headers(make_user("veg"))
    added = client.post("/api/cart/items", json={"dish_id": VEG_DISH}, headers=headers)
    assert added.json()["total"] == 343
    refused = client.post("/api/cart/items", json={"dish_id": NONVEG_DISH}, headers=headers)
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "DIET_CONFLICT"
    changed = client.put(f"/api/cart/items/{VEG_DISH}", json={"quantity": 2}, headers=headers)
    assert changed.json() == client.get("/api/cart", headers=headers).json()


def test_changing_city_empties_the_cart_but_a_new_address_keeps_it(client, make_user, auth_headers):
    headers = auth_headers(make_user())
    client.post("/api/cart/items", json={"dish_id": "D0001"}, headers=headers)

    def deliver_to(address, city):
        body = {"address": address, "city": city}
        response = client.put("/api/profile/location", json=body, headers=headers)
        assert response.is_success
        profile = client.get("/api/profile", headers=headers).json()
        assert (profile["address"], profile["city"], profile["diet"]) == (address, city, "nonveg")
        return client.get("/api/cart", headers=headers).json()

    assert len(deliver_to("Hotel, 5 MG Road", "Bengaluru")["items"]) == 1
    emptied = deliver_to("Hotel, 9 Hill Road", "Mumbai")
    assert (emptied["items"], emptied["restaurant"]) == ([], None)
