"""Dishes that suit the time of day and the weather, chosen without an AI model."""

from collections.abc import Iterator
from itertools import chain, islice

from pydantic import BaseModel
from sqlalchemy.orm import Session

from twiggy.core import clock
from twiggy.core.catalogue import allowed_dishes, dish_eta
from twiggy.core.meals import MealPeriod, meal_period
from twiggy.core.weather import Weather, current_weather
from twiggy.models import Dish, User

MOST_SUGGESTIONS = 4
_FOR_MEAL = {
    MealPeriod.BREAKFAST: ["Idli Sambar", "Masala Dosa", "Medu Vada", "Rava Upma", "Aloo Paratha"],
    MealPeriod.LUNCH: ["Thali", "Biryani", "Chole Bhature", "Lemon Rice", "Fish Fry"],
    MealPeriod.SNACK: ["Pani Puri", "Vada Pav", "Bhel Puri", "Dabeli", "Kathi Roll", "Chaat"],
    MealPeriod.DINNER: ["Biryani", "Dal Makhani", "Paneer", "Butter Chicken", "Curry", "Khichdi"],
    MealPeriod.LATE_NIGHT: ["Brownie", "Gulab Jamun", "Noodles", "Fried Rice", "Kathi Roll"],
}
_FOR_WEATHER = {
    "rainy": ["Pav Bhaji", "Vada Pav", "Chilli Paneer", "Manchurian"],
    "cold": ["Dal Makhani", "Rogan Josh", "Gulab Jamun", "Khichdi"],
    "hot": ["Fruit Custard", "Salad", "Rasmalai", "Sprouts Chaat"],
    "pleasant": [],
}


class SuggestedDish(BaseModel):
    dish_id: str
    name: str
    restaurant_name: str
    price: int
    eta_minutes: int


class Suggestions(BaseModel):
    period: MealPeriod
    weather: Weather | None
    dishes: list[SuggestedDish]


def suggest(session: Session, user: User) -> Suggestions:
    profile = user.profile
    period = meal_period(clock.utc_now())
    weather = current_weather(profile.city)
    chosen = _choose(allowed_dishes(session, profile), period, weather)
    return Suggestions(
        period=period,
        weather=weather,
        dishes=[
            SuggestedDish(
                dish_id=dish.id,
                name=dish.name,
                restaurant_name=dish.restaurant.name,
                price=dish.price,
                eta_minutes=dish_eta(dish, profile),
            )
            for dish in chosen
        ],
    )


def _choose(dishes: list[Dish], period: MealPeriod, weather: Weather | None) -> list[Dish]:
    """One for the weather, then for the meal, then the best rated. Sizes count as one dish."""
    for_weather = _named(dishes, _FOR_WEATHER[weather.feels] if weather else [])
    for_meal = _named(dishes, _FOR_MEAL[period])
    chosen: dict[str, Dish] = {}
    for dish in chain(islice(for_weather, 1), for_meal, dishes):
        chosen.setdefault(dish.name.split(" (")[0], dish)
        if len(chosen) == MOST_SUGGESTIONS:
            break
    return list(chosen.values())


def _named(dishes: list[Dish], names: list[str]) -> Iterator[Dish]:
    return (dish for dish in dishes if any(name in dish.name for name in names))
