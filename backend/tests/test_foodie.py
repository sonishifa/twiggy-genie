import pytest
from sqlalchemy import select

from twiggy.core.cart import add_item
from twiggy.core.foodie import foodie
from twiggy.core.orders import place, preview
from twiggy.models import Dish, Order, OrderItem, OrderStatus, Restaurant


@pytest.fixture
def deliver(db):
    def order(user, name, status=OrderStatus.DELIVERED, member=None):
        dish = db.scalars(
            select(Dish)
            .join(Restaurant)
            .where(Dish.name.startswith(name), Restaurant.is_open)
            .where(Restaurant.city == user.profile.city)
            .order_by(Dish.id)
        ).first()
        add_item(db, user, dish.id, replace_cart=True)
        placed = place(db, user, preview(db, user).confirmation_id).order
        assert placed
        db.get_one(Order, placed.id).status = status
        for item in db.scalars(select(OrderItem).where(OrderItem.order_id == placed.id)):
            item.member_name = member
        db.flush()

    return order


def tried(shown):
    return [dish.name for dish in shown.dishes if dish.times_ordered]


def test_someone_new_has_everything_left_to_try_and_no_title(db, make_user):
    shown = foodie(db, make_user())
    assert len(shown.dishes) == 46
    assert tried(shown) == []
    assert shown.title is None


def test_each_kind_of_dish_is_collected_once_whatever_its_size(db, make_user, deliver):
    user = make_user()
    deliver(user, "Masala Dosa")
    deliver(user, "Gulab Jamun")
    deliver(user, "Gulab Jamun")
    shown = foodie(db, user)
    assert tried(shown) == ["Gulab Jamun", "Masala Dosa"]
    assert shown.dishes[0].times_ordered == 2
    assert len(shown.dishes) == 46


def test_only_their_own_delivered_food_counts(db, make_user, deliver):
    user = make_user()
    deliver(user, "Masala Dosa", status=OrderStatus.CANCELLED)
    deliver(user, "Dal Makhani", status=OrderStatus.PREPARING)
    deliver(user, "Gulab Jamun", member="Riya")
    deliver(make_user(), "Pani Puri")
    shown = foodie(db, user)
    assert tried(shown) == []
    assert shown.title is None


def test_dishes_they_cannot_eat_are_not_left_to_try(db, make_user, deliver):
    user = make_user(diet="veg", allergens=["peanut"])
    names = {dish.name for dish in foodie(db, user).dishes}
    assert "Masala Dosa" in names
    assert not {"Butter Chicken", "Egg Biryani", "Peanut Chikki"} & names


def test_a_dish_tried_before_a_change_of_diet_stays_collected(db, make_user, deliver):
    user = make_user()
    deliver(user, "Butter Chicken")
    user.profile.diet = "veg"
    assert tried(foodie(db, user)) == ["Butter Chicken"]


@pytest.mark.parametrize(
    ("dishes", "title"),
    [
        (["Kadai Paneer", "Chilli Paneer", "Masala Dosa"], "Paneer Premi"),
        (["Masala Dosa", "Idli Sambar", "Gulab Jamun"], "Dosa Dost"),
        (["Veg Hakka Noodles"], "Noodle Ninja"),
        # On a tie, the title fits the dish listed first.
        (["Kadai Paneer", "Gulab Jamun"], "Meetha Master"),
        (["Gulab Jamun", "Rasmalai", "Pani Puri"], "Meetha Master"),
    ],
)
def test_the_title_follows_what_they_order_most(db, make_user, deliver, dishes, title):
    user = make_user()
    for name in dishes:
        deliver(user, name)
    assert foodie(db, user).title == title


def test_foodie_over_http(client, make_user, auth_headers):
    reply = client.get("/api/foodie", headers=auth_headers(make_user()))
    assert reply.status_code == 200
    assert reply.json()["title"] is None
    assert client.get("/api/foodie").status_code == 401
