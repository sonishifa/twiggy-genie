from twiggy.core.taste import DishSpace, similarity, taste_of
from twiggy.models import Dish, Restaurant


def dish(name, cuisine, spice=2, price=250, veg_type="veg"):
    restaurant = Restaurant(cuisine=cuisine)
    return Dish(name=name, spice_level=spice, price=price, veg_type=veg_type, restaurant=restaurant)


KADAI = dish("Kadai Paneer", "North Indian", spice=3)
BUTTER = dish("Paneer Butter Masala (Large)", "North Indian")
CHILLI = dish("Chilli Paneer", "Chinese", spice=4)
JAMUN = dish("Gulab Jamun", "Desserts", spice=0, price=120)
SPACE = DishSpace([KADAI, BUTTER, CHILLI, JAMUN])


def alike(one, other):
    return similarity(SPACE.vector(one), SPACE.vector(other))


def test_closer_dishes_score_higher():
    assert alike(KADAI, KADAI) > 0.999
    assert alike(KADAI, BUTTER) > alike(KADAI, CHILLI) > alike(KADAI, JAMUN)


def test_size_does_not_change_the_kind_of_dish():
    assert alike(KADAI, dish("Kadai Paneer (Combo)", "North Indian", spice=3)) > 0.999


def test_a_taste_leans_towards_the_heavier_orders():
    taste = taste_of([(SPACE.vector(JAMUN), 1.0), (SPACE.vector(KADAI), 3.0)])
    assert similarity(taste, SPACE.vector(BUTTER)) > similarity(taste, SPACE.vector(JAMUN)) / 2
    assert similarity(taste, SPACE.vector(KADAI)) > similarity(taste, SPACE.vector(JAMUN))
