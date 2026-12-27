from datetime import UTC, datetime, timedelta

import pytest

from twiggy.core.meals import MealPeriod, meal_period
from twiggy.core.suggestions import suggest
from twiggy.core.weather import current_weather
from twiggy.models import Dish

IST = timedelta(hours=5, minutes=30)
RAIN = {"temperature_2m": 22.0, "weather_code": 61, "is_day": 1}


def at_ist(hour, minute=0):
    return datetime(2026, 12, 26, hour, minute, tzinfo=UTC) - IST


@pytest.mark.parametrize(
    ("hour", "minute", "period"),
    [
        (4, 59, "late_night"),
        (5, 0, "breakfast"),
        (10, 59, "breakfast"),
        (11, 0, "lunch"),
        (15, 59, "lunch"),
        (16, 0, "snack"),
        (18, 59, "snack"),
        (19, 0, "dinner"),
        (22, 59, "dinner"),
        (23, 0, "late_night"),
    ],
)
def test_meal_periods_change_on_the_hour_in_india(hour, minute, period):
    assert meal_period(at_ist(hour, minute)) == MealPeriod(period)


DECEMBER, JUNE = datetime(2026, 12, 26, tzinfo=UTC), datetime(2026, 6, 26, tzinfo=UTC)


@pytest.mark.parametrize(
    ("day", "temperature", "code", "feels"),
    [
        (JUNE, 22, 61, "rainy"),
        (JUNE, 35, 95, "rainy"),
        (DECEMBER, 12, 53, "rainy"),
        (JUNE, 36, 0, "hot"),
        (DECEMBER, 12, 3, "cold"),
        (DECEMBER, 25, 1, "cool"),
        (DECEMBER, 26, 1, "pleasant"),
        (JUNE, 25, 1, "pleasant"),
    ],
)
def test_weather_feels_as_the_temperature_and_season_say(
    forecast, clock, day, temperature, code, feels
):
    clock.now = day
    forecast.side_effect = None
    forecast.return_value = RAIN | {"temperature_2m": temperature, "weather_code": code}
    weather = current_weather("Pune")
    assert weather and weather.feels == feels


@pytest.mark.parametrize(
    ("code", "sky"),
    [(0, "clear"), (1, "clear"), (3, "cloudy"), (45, "foggy"), (61, "rainy"), (95, "stormy")],
)
def test_the_sky_is_what_can_be_seen(forecast, code, sky):
    forecast.side_effect = None
    forecast.return_value = RAIN | {"weather_code": code, "is_day": 0}
    weather = current_weather("Pune")
    assert weather and weather.sky == sky and not weather.is_day


def test_weather_is_asked_for_once_every_half_hour_per_city(forecast, clock):
    forecast.side_effect = None
    forecast.return_value = RAIN
    for city in ("Pune", "Pune", "Delhi"):
        current_weather(city)
    assert forecast.call_count == 2
    clock.advance(minutes=31)
    current_weather("Pune")
    assert forecast.call_count == 3


def backup_reading(symbol):
    return {
        "instant": {"details": {"air_temperature": 22.4}},
        "next_1_hours": {"summary": {"symbol_code": symbol}},
    }


@pytest.mark.parametrize(
    ("symbol", "hour", "sky", "is_day"),
    [
        ("clearsky_night", 5, "clear", False),
        ("fair_day", 18, "clear", True),
        ("partlycloudy_day", 13, "cloudy", True),
        ("lightrainshowers_day", 13, "rainy", True),
        ("heavyrainandthunder", 13, "stormy", True),
        # Without a day or night symbol, the hour decides.
        ("fog", 7, "foggy", True),
        ("rain", 20, "rainy", False),
    ],
)
def test_a_second_service_answers_when_the_first_refuses(
    backup_forecast, clock, symbol, hour, sky, is_day
):
    clock.now = at_ist(hour)
    backup_forecast.side_effect = None
    backup_forecast.return_value = backup_reading(symbol)
    weather = current_weather("Pune")
    assert weather and weather.source == "MET Norway"
    assert (weather.temperature, weather.sky, weather.is_day) == (22.4, sky, is_day)


def test_the_second_service_is_not_asked_when_the_first_answers(forecast, backup_forecast):
    forecast.side_effect = None
    forecast.return_value = RAIN
    weather = current_weather("Pune")
    assert weather and weather.source == "Open-Meteo"
    assert not backup_forecast.called


def test_without_weather_the_time_of_day_still_gives_suggestions(db, make_user, clock, forecast):
    clock.now = at_ist(8)
    user = make_user()
    suggest(db, user)
    shown = suggest(db, user)
    assert forecast.call_count == 1
    assert shown.weather is None
    assert shown.period == "breakfast"
    assert {dish.name.split(" (")[0] for dish in shown.dishes} <= {
        "Idli Sambar",
        "Masala Dosa",
        "Mysore Masala Dosa",
        "Medu Vada",
        "Rava Upma",
        "Aloo Paratha",
    }


def test_rain_puts_a_rainy_day_dish_first(db, make_user, clock, forecast):
    clock.now = at_ist(13)
    forecast.side_effect = None
    forecast.return_value = RAIN
    shown = suggest(db, make_user())
    assert shown.weather and shown.weather.feels == "rainy"
    assert shown.dishes[0].name.split(" (")[0] in {
        "Pav Bhaji",
        "Vada Pav",
        "Chilli Paneer",
        "Veg Manchurian",
    }


@pytest.mark.parametrize("hour", [8, 13, 17, 20, 1])
@pytest.mark.parametrize("city", ["Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune"])
def test_suggestions_always_fit_the_profile(db, make_user, clock, hour, city):
    clock.now = at_ist(hour)
    user = make_user(diet="jain", allergens=["dairy", "peanut"], city=city, budget=300)
    shown = suggest(db, user).dishes
    assert 1 <= len(shown) <= 4
    assert len({dish.name.split(" (")[0] for dish in shown}) == len(shown)
    for dish in shown:
        stored = db.get_one(Dish, dish.dish_id)
        assert stored.jain_friendly and stored.restaurant.is_open
        assert stored.restaurant.city == city
        assert not {"dairy", "peanut"} & set(stored.allergens)


def test_sizes_of_one_dish_are_suggested_once(db, make_user, clock):
    clock.now = at_ist(8)
    names = [dish.name.split(" (")[0] for dish in suggest(db, make_user()).dishes]
    assert len(names) == 4
    assert len(set(names)) == 4


def test_suggestions_over_http(client, make_user, auth_headers):
    reply = client.get("/api/suggestions", headers=auth_headers(make_user()))
    assert reply.status_code == 200
    assert reply.json()["dishes"]
