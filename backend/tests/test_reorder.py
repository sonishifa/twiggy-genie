import pytest

from twiggy.core.accounts import ProfileData, update_profile
from twiggy.core.cart import add_item, view
from twiggy.core.errors import DomainError
from twiggy.core.orders import place, preview
from twiggy.core.reorder import reorder
from twiggy.models import Diet, OrderItem

DOSA, CHICKEN = "D0001", "D0002"


@pytest.fixture
def shopper(db, make_user):
    return make_user(diet="nonveg", budget=5000)


@pytest.fixture
def past_order(db, shopper):
    add_item(db, shopper, DOSA, 2)
    add_item(db, shopper, CHICKEN)
    order = place(db, shopper, preview(db, shopper).confirmation_id).order
    assert order
    return order


def refusal(action):
    with pytest.raises(DomainError) as error:
        action()
    return error.value.code


def test_the_same_dishes_go_back_in_the_cart(db, shopper, past_order):
    cart = reorder(db, shopper, past_order.id)
    assert [(line.dish_id, line.quantity) for line in cart.items] == [(DOSA, 2), (CHICKEN, 1)]


def test_a_dish_that_no_longer_fits_is_refused(db, shopper, past_order):
    veg = ProfileData.model_validate(shopper.profile).model_copy(update={"diet": Diet.VEG})
    update_profile(db, shopper, veg)
    assert refusal(lambda: reorder(db, shopper, past_order.id)) == "DIET_CONFLICT"


def test_a_cart_is_replaced_only_when_asked(db, shopper, past_order):
    add_item(db, shopper, DOSA)
    assert refusal(lambda: reorder(db, shopper, past_order.id)) == "CART_NOT_EMPTY"
    assert view(db, shopper).total == 343
    assert len(reorder(db, shopper, past_order.id, replace_cart=True).items) == 2


def test_friends_dishes_are_left_out(db, shopper, past_order):
    for item in db.query(OrderItem).where(OrderItem.dish_id == CHICKEN):
        item.member_name = "Riya"
    cart = reorder(db, shopper, past_order.id)
    assert [line.dish_id for line in cart.items] == [DOSA]


def test_someone_elses_order_cannot_be_repeated(db, make_user, past_order):
    assert refusal(lambda: reorder(db, make_user(), past_order.id)) == "NOT_FOUND"


def test_reordering_over_http(client, shopper, past_order, auth_headers):
    url, headers = f"/api/orders/{past_order.id}/reorder", auth_headers(shopper)
    assert client.post(url, json={}, headers=headers).json()["total"] == past_order.total
    refused = client.post(url, json={}, headers=headers)
    assert refused.json()["error"]["code"] == "CART_NOT_EMPTY"
    assert client.post(url, json={"replace_cart": True}, headers=headers).is_success
