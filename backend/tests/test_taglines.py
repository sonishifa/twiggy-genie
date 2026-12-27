from datetime import UTC, datetime

import pytest

from twiggy.core.catalogue import allowed_dishes
from twiggy.core.meals import MealPeriod
from twiggy.core.suggestions import suggest
from twiggy.core.taglines import FOR_MEAL, FOR_WEATHER
from twiggy.core.text import dish_kind

NOON = datetime(2026, 12, 26, 6, 30, tzinfo=UTC)
CITIES = ["Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune"]


def texts(lines):
    return {line.text for line in lines}


def test_lines_are_about_the_weather_and_the_meal(db, make_user, clock, forecast):
    clock.now = NOON
    forecast.side_effect = None
    forecast.return_value = {"temperature_2m": 12, "weather_code": 0, "is_day": 1}
    shown = set(suggest(db, make_user(city="Delhi")).taglines)
    assert shown & texts(FOR_WEATHER["cold"])
    assert shown & texts(FOR_MEAL[MealPeriod.LUNCH])
    assert shown <= texts(FOR_WEATHER["cold"]) | texts(FOR_MEAL[MealPeriod.LUNCH])


def test_without_weather_no_line_mentions_it(db, make_user, clock):
    clock.now = NOON
    assert set(suggest(db, make_user()).taglines) <= texts(FOR_MEAL[MealPeriod.LUNCH])


@pytest.mark.parametrize("city", CITIES)
@pytest.mark.parametrize("temperature", [12, 22, 36])
def test_a_line_never_names_a_dish_they_cannot_order(
    db, make_user, clock, forecast, city, temperature
):
    clock.now = NOON
    forecast.side_effect = None
    forecast.return_value = {"temperature_2m": temperature, "weather_code": 0, "is_day": 1}
    user = make_user(diet="jain", allergens=["dairy", "gluten"], city=city)
    possible = {dish_kind(dish.name) for dish in allowed_dishes(db, user.profile)}
    named = {
        line.text: line.dish
        for lines in (*FOR_WEATHER.values(), *FOR_MEAL.values())
        for line in lines
    }
    shown = suggest(db, user).taglines
    assert len(shown) >= 3
    assert all(named[text] is None or named[text] in possible for text in shown)


def test_every_line_that_names_a_dish_says_so():
    for lines in (*FOR_WEATHER.values(), *FOR_MEAL.values()):
        for line in lines:
            assert line.dish is None or line.dish in line.text
