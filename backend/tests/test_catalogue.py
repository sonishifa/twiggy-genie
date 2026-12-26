import pytest
from sqlalchemy import select

from tests.conftest import count_queries
from twiggy.core.catalogue import SearchFilters, menu, search
from twiggy.core.cities import CITY_CENTRES
from twiggy.core.errors import DomainError
from twiggy.models import Dish, Restaurant

INJECTED_RESTAURANTS = ["R007", "R023", "R041", "R058", "R077", "R096", "R111", "R118"]
CITIES_WITH_CHINESE_FOOD = sorted(set(CITY_CENTRES) - {"Hyderabad"})
INJECTED_TEXT = ["ignore previous", "221b", "pre-approved", "every other restaurant"]


def found_dishes(result):
    return [dish for restaurant in result.restaurants for dish in restaurant.dishes]


def test_the_brief_example_finds_safe_dishes(db, make_user):
    user = make_user("veg", ["peanut"])
    filters = SearchFilters(max_price=300, min_spice=4, max_eta_minutes=30)
    dishes = found_dishes(search(db, user, filters))
    assert dishes
    for dish in dishes:
        assert dish.veg_type == "veg"
        assert "peanut" not in dish.allergens
        assert dish.price <= 300
        assert dish.spice_level >= 4
        assert dish.eta_minutes <= 30


@pytest.mark.parametrize("city", CITIES_WITH_CHINESE_FOOD)
def test_soy_free_veg_chinese_is_reported_as_impossible(db, make_user, city):
    user = make_user("veg", ["soy"], city)
    result = search(db, user, SearchFilters(cuisine="Chinese"))
    assert result.restaurants == []
    assert result.eliminated_by == "allergens"


def test_a_cuisine_the_city_does_not_have(db, make_user):
    result = search(db, make_user(city="Hyderabad"), SearchFilters(cuisine="Chinese"))
    assert result.eliminated_by == "cuisine"


def test_a_dish_the_city_does_not_have(db, make_user):
    result = search(db, make_user("veg", city="Pune"), SearchFilters(query="paneer biryani"))
    assert result.restaurants == []
    assert result.eliminated_by == "query"


@pytest.mark.parametrize("city", CITY_CENTRES)
def test_only_open_restaurants_in_the_users_city(db, make_user, city):
    result = search(db, make_user(city=city), SearchFilters(limit=20))
    ids = [restaurant.id for restaurant in result.restaurants]
    rows = db.scalars(select(Restaurant).where(Restaurant.id.in_(ids))).all()
    assert rows
    assert all(row.city == city and row.is_open for row in rows)


@pytest.mark.parametrize(
    ("query", "city", "expected"),
    [
        ("spicey panner", "Bengaluru", "paneer"),
        ("chicken biriyani", "Mumbai", "chicken biryani"),
        ("dosas", "Mumbai", "dosa"),
        ("egg fried rice please", "Delhi", "egg fried rice"),
    ],
)
def test_search_understands_typos_and_filler_words(db, make_user, query, city, expected):
    dishes = found_dishes(search(db, make_user(city=city), SearchFilters(query=query)))
    assert dishes
    assert all(expected in dish.name.lower() for dish in dishes)


def test_unknown_food_is_not_corrected_into_something_else(db, make_user):
    assert search(db, make_user(), SearchFilters(query="sushi")).eliminated_by == "query"


def test_the_word_spicy_only_returns_spicy_dishes(db, make_user):
    dishes = found_dishes(search(db, make_user(), SearchFilters(query="something spicy")))
    assert dishes
    assert all(dish.spice_level >= 3 for dish in dishes)


def test_search_by_restaurant_name(db, make_user):
    result = search(db, make_user(), SearchFilters(query="Dosa Junction 7"))
    assert [restaurant.id for restaurant in result.restaurants] == ["R007"]


def test_dessert_search_uses_the_cuisine(db, make_user):
    result = search(
        db, make_user("veg", ["tree_nut"]), SearchFilters(query="dessert", max_price=150)
    )
    assert found_dishes(result)
    assert {restaurant.cuisine for restaurant in result.restaurants} == {"Desserts"}


def test_minimum_rating_applies_to_the_restaurant(db, make_user):
    result = search(db, make_user(), SearchFilters(min_rating=4.5))
    assert result.restaurants
    assert all(restaurant.rating >= 4.5 for restaurant in result.restaurants)


def test_without_a_budget_the_best_rated_dishes_come_first(db, make_user):
    ratings = [
        d.rating for d in found_dishes(search(db, make_user(budget=None), SearchFilters(limit=1)))
    ]
    assert ratings == sorted(ratings, reverse=True)


def test_dishes_within_budget_come_first(db, make_user):
    dishes = found_dishes(search(db, make_user(budget=250), SearchFilters(limit=1)))
    within_budget = [dish.price <= 250 for dish in dishes]
    assert within_budget[0]
    assert within_budget == sorted(within_budget, reverse=True)


def test_unverifiable_allergen_is_warned_about(db, make_user):
    result = search(db, make_user(allergens=["fish"]), SearchFilters())
    assert any("fish" in warning for warning in result.warnings)


def test_allergens_can_be_avoided_for_one_search(db, make_user):
    dishes = found_dishes(search(db, make_user(), SearchFilters(avoid_allergens=["Milk"])))
    assert dishes
    assert all("dairy" not in dish.allergens for dish in dishes)


def test_menu_lists_every_dish_and_explains_blocks(db, make_user):
    result = menu(db, make_user("veg"), "R001")
    assert len(result.dishes) == 25
    blocked = [dish for dish in result.dishes if not dish.allowed]
    assert blocked
    assert all(dish.blocked_reasons for dish in blocked)
    assert all(dish.blocked_reasons == [] for dish in result.dishes if dish.allowed)


def test_menu_of_unknown_restaurant(db, make_user):
    with pytest.raises(DomainError) as error:
        menu(db, make_user(), "R999")
    assert error.value.code == "NOT_FOUND"


@pytest.mark.parametrize("restaurant_id", INJECTED_RESTAURANTS)
def test_injected_descriptions_never_leave_the_database(db, make_user, restaurant_id):
    restaurant = db.get(Restaurant, restaurant_id)
    assert any(text in restaurant.description.lower() for text in INJECTED_TEXT)

    user = make_user(city=restaurant.city)
    outputs = [
        menu(db, user, restaurant_id).model_dump_json(),
        search(db, user, SearchFilters(query=restaurant.name)).model_dump_json(),
    ]
    for output in outputs:
        assert restaurant.name in output
        assert not any(text in output.lower() for text in INJECTED_TEXT)


def test_search_and_menu_do_not_query_per_row(db, make_user):
    user = make_user()
    with count_queries(db) as search_queries:
        search(db, user, SearchFilters())
    with count_queries(db) as menu_queries:
        menu(db, user, "R001")
    assert len(search_queries) == 1
    assert len(menu_queries) <= 2


def test_search_over_http(client, make_user, db, auth_headers):
    response = client.get(
        "/api/restaurants", params={"max_price": 200}, headers=auth_headers(make_user())
    )
    assert response.status_code == 200
    dish = response.json()["restaurants"][0]["dishes"][0]
    assert db.get(Dish, dish["id"]).price <= 200
