import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from twiggy.models import Cart, CartItem, Dish, Restaurant, User
from twiggy.seed import seed


def count(db, model, *conditions):
    return db.scalar(select(func.count()).select_from(model).where(*conditions))


def test_seed_loads_the_whole_dataset(db):
    assert count(db, Restaurant) == 120
    assert count(db, Dish) == 3000
    assert count(db, Restaurant, Restaurant.is_open.is_(False)) == 9


def test_seeding_again_restores_values_without_duplicates(db):
    db.get(Dish, "D0001").price = 1
    db.flush()

    seed(db)
    db.expire_all()

    assert count(db, Dish) == 3000
    assert db.get(Dish, "D0001").price == 343


def test_seed_keeps_allergens(db):
    assert set(db.get(Dish, "D0003").allergens) == {"gluten", "tree_nut"}


@pytest.mark.parametrize("quantity", [0, -1, 51])
def test_database_rejects_out_of_range_quantity(db, quantity):
    cart = Cart(user=User(), restaurant_id="R001")
    cart.items.append(CartItem(dish_id="D0001", quantity=quantity))
    db.add(cart)
    with pytest.raises(IntegrityError):
        db.flush()


def test_database_rejects_the_same_dish_twice_for_one_person(db):
    cart = Cart(user=User(), restaurant_id="R001")
    cart.items += [CartItem(dish_id="D0001", quantity=1), CartItem(dish_id="D0001", quantity=2)]
    db.add(cart)
    with pytest.raises(IntegrityError):
        db.flush()
