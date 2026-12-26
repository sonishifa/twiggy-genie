import pytest
from sqlalchemy import select

from twiggy.core.cart import add_item
from twiggy.core.orders import cancel, place, preview
from twiggy.core.recommendations import recommend
from twiggy.core.suggestions import suggest
from twiggy.models import Dish, OrderItem, Restaurant


@pytest.fixture
def order(db):
    def place_order(user, name):
        dish = db.scalars(
            select(Dish)
            .join(Restaurant)
            .where(Dish.name.startswith(name), Restaurant.is_open)
            .where(Restaurant.city == user.profile.city)
            .order_by(Dish.id)
        ).first()
        add_item(db, user, dish.id, replace_cart=True)
        return place(db, user, preview(db, user).confirmation_id).order

    return place_order


def kinds(picks):
    return [pick.name.split(" (")[0] for pick in picks]


def cuisines(db, picks):
    return [db.get_one(Dish, pick.dish_id).restaurant.cuisine for pick in picks]


def test_someone_new_gets_no_picks(db, make_user):
    assert recommend(db, make_user()) == []


@pytest.mark.parametrize(
    ("city", "ordered", "cuisine"),
    [
        ("Bengaluru", "Gulab Jamun", "Desserts"),
        ("Bengaluru", "Masala Dosa", "South Indian"),
        ("Mumbai", "Prawn Curry", "Seafood"),
    ],
)
def test_the_first_pick_is_like_what_they_ordered(db, make_user, order, city, ordered, cuisine):
    user = make_user(city=city)
    order(user, ordered)
    picks = recommend(db, user)
    assert cuisines(db, picks)[0] == cuisine
    assert picks[0].because_of == ordered


def test_sharing_only_the_word_masala_is_not_enough(db, make_user, order):
    user = make_user(city="Pune")
    order(user, "Paneer Butter Masala")
    assert "Masala Dosa" not in kinds(recommend(db, user))


def test_picks_are_new_and_different_from_each_other(db, make_user, order):
    user = make_user()
    order(user, "Kadai Paneer")
    order(user, "Veg Hakka Noodles")
    picks = kinds(recommend(db, user))
    assert len(picks) == len(set(picks)) == 4
    assert not {"Kadai Paneer", "Veg Hakka Noodles"} & set(picks)


def test_recent_orders_matter_more(db, make_user, order, clock):
    user = make_user()
    order(user, "Gulab Jamun")
    clock.advance(days=120)
    order(user, "Masala Dosa")
    picks = recommend(db, user)
    assert cuisines(db, picks)[0] == "South Indian"


def test_a_dish_unlike_anything_they_ordered_is_not_picked(db, make_user, order):
    user = make_user()
    order(user, "Gulab Jamun")
    picks = recommend(db, user, avoid_allergens=["peanut", "egg"])
    assert set(cuisines(db, picks)) == {"Desserts"}


@pytest.mark.parametrize("city", ["Bengaluru", "Delhi", "Pune"])
def test_picks_always_fit_the_profile_and_the_chat(db, make_user, order, city):
    user = make_user(diet="veg", allergens=["peanut"], city=city, budget=400)
    order(user, "Veg Hakka Noodles")
    picks = recommend(db, user, avoid_allergens=["dairy"])
    assert picks
    for pick in picks:
        dish = db.get_one(Dish, pick.dish_id)
        assert dish.veg_type == "veg" and dish.price <= 400
        assert not {"peanut", "dairy"} & set(dish.allergens)
        assert dish.restaurant.is_open and dish.restaurant.city == city


def test_cancelled_orders_and_friends_dishes_say_nothing_about_taste(db, make_user, order):
    user = make_user()
    cancel(db, user, order(user, "Gulab Jamun").id)
    order(user, "Masala Dosa")
    for item in db.scalars(select(OrderItem).where(OrderItem.name.startswith("Masala Dosa"))):
        item.member_name = "Riya"
    db.flush()
    assert recommend(db, user) == []


def test_a_dish_is_not_shown_both_as_a_pick_and_for_the_moment(db, make_user, order):
    user = make_user()
    order(user, "Kadai Paneer")
    shown = suggest(db, user)
    assert len(shown.picked) == 4
    assert not set(kinds(shown.picked)) & set(kinds(shown.dishes))
