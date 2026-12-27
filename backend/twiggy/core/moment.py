"""What suits the time of day and the weather."""

from dataclasses import dataclass

from twiggy.core import clock
from twiggy.core.meals import MealPeriod, meal_period
from twiggy.core.weather import Weather, current_weather
from twiggy.models import Dish

_FOR_MEAL = {
    MealPeriod.BREAKFAST: ["Idli Sambar", "Masala Dosa", "Medu Vada", "Rava Upma", "Aloo Paratha"],
    MealPeriod.LUNCH: ["Thali", "Biryani", "Chole Bhature", "Lemon Rice", "Fish Fry"],
    MealPeriod.SNACK: ["Pani Puri", "Vada Pav", "Bhel Puri", "Dabeli", "Kathi Roll", "Chaat"],
    MealPeriod.DINNER: ["Biryani", "Dal Makhani", "Paneer", "Butter Chicken", "Curry", "Khichdi"],
    MealPeriod.LATE_NIGHT: ["Brownie", "Gulab Jamun", "Noodles", "Fried Rice", "Kathi Roll"],
}
_WARMING = ["Dal Makhani", "Rogan Josh", "Gulab Jamun", "Khichdi"]
_FOR_WEATHER = {
    "rainy": ["Pav Bhaji", "Vada Pav", "Chilli Paneer", "Manchurian"],
    "cold": _WARMING,
    "cool": _WARMING,
    "hot": ["Fruit Custard", "Salad", "Rasmalai", "Sprouts Chaat"],
    "pleasant": [],
}


@dataclass(frozen=True)
class Moment:
    period: MealPeriod
    weather: Weather | None

    def suits_meal(self, dish: Dish) -> bool:
        return any(name in dish.name for name in _FOR_MEAL[self.period])

    def suits_weather(self, dish: Dish) -> bool:
        names = _FOR_WEATHER[self.weather.feels] if self.weather else []
        return any(name in dish.name for name in names)

    def suits(self, dish: Dish) -> bool:
        return self.suits_meal(dish) or self.suits_weather(dish)


def current_moment(city: str) -> Moment:
    return Moment(meal_period(clock.utc_now()), current_weather(city))
