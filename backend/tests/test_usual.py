import pytest

from twiggy.core.accounts import ProfileData, update_profile
from twiggy.core.cart import add_item
from twiggy.core.orders import cancel, place, preview
from twiggy.core.usual import usual_dishes
from twiggy.models import Diet, Restaurant

DOSA, NUTTY = "D0001", "D0003"


@pytest.fixture
def order(db):
    def place_order(user, dish_id):
        add_item(db, user, dish_id, replace_cart=True)
        return place(db, user, preview(db, user).confirmation_id).order

    return place_order


def test_the_most_ordered_dish_comes_first_then_the_latest(db, make_user, order, clock):
    user = make_user()
    for dish_id in (DOSA, NUTTY, NUTTY, DOSA, "D0002"):
        order(user, dish_id)
        clock.advance(minutes=5)
    usual = usual_dishes(db, user)
    assert [(dish.dish_id, dish.times_ordered) for dish in usual] == [
        (DOSA, 2),
        (NUTTY, 2),
        ("D0002", 1),
    ]
    assert usual[0].blocked_reason is None


def test_a_dish_that_no_longer_fits_the_profile_is_blocked(db, make_user, order):
    user = make_user()
    order(user, NUTTY)
    update_profile(
        db, user, ProfileData(address="x", city="Bengaluru", diet=Diet.NONVEG, allergens=["nuts"])
    )
    assert "nut" in (usual_dishes(db, user)[0].blocked_reason or "")


def test_a_closed_restaurant_is_blocked(db, make_user, order):
    user = make_user()
    order(user, DOSA)
    db.get_one(Restaurant, "R001").is_open = False
    assert "closed" in (usual_dishes(db, user)[0].blocked_reason or "")


def test_the_usual_from_one_restaurant(db, make_user, order):
    user = make_user()
    order(user, DOSA)
    assert len(usual_dishes(db, user, "chaat hub")) == 1
    assert usual_dishes(db, user, "Pizza Palace") == []


def test_cancelled_orders_and_other_users_do_not_count(db, make_user, order):
    user, stranger = make_user(), make_user()
    cancel(db, user, order(user, DOSA).id)
    order(stranger, DOSA)
    assert usual_dishes(db, user) == []
