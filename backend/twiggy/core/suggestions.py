"""What to show before someone asks for anything."""

from itertools import chain, islice

from pydantic import BaseModel
from sqlalchemy.orm import Session

from twiggy.core.catalogue import allowed_dishes, suggested_dish
from twiggy.core.meals import MealPeriod
from twiggy.core.moment import Moment, current_moment
from twiggy.core.recommendations import recommend
from twiggy.core.taglines import taglines
from twiggy.core.text import dish_kind
from twiggy.core.views import PickedDish, SuggestedDish
from twiggy.core.weather import Weather
from twiggy.models import Dish, User

MOST_SUGGESTIONS = 4


class Suggestions(BaseModel):
    period: MealPeriod
    weather: Weather | None
    dishes: list[SuggestedDish]
    # From past orders, so empty for someone new.
    picked: list[PickedDish]
    taglines: list[str]


def suggest(session: Session, user: User) -> Suggestions:
    profile = user.profile
    moment = current_moment(profile.city)
    picked = recommend(session, user)
    already_shown = {dish_kind(dish.name) for dish in picked}
    allowed = allowed_dishes(session, profile)
    others = [dish for dish in allowed if dish_kind(dish.name) not in already_shown]
    return Suggestions(
        period=moment.period,
        weather=moment.weather,
        dishes=[suggested_dish(dish, profile) for dish in _choose(others, moment)],
        picked=picked,
        taglines=taglines(moment, {dish_kind(dish.name) for dish in allowed}),
    )


def _choose(dishes: list[Dish], moment: Moment) -> list[Dish]:
    """One for the weather, then for the meal, then the best rated. Sizes count as one dish."""
    for_weather = filter(moment.suits_weather, dishes)
    for_meal = filter(moment.suits_meal, dishes)
    chosen: dict[str, Dish] = {}
    for dish in chain(islice(for_weather, 1), for_meal, dishes):
        chosen.setdefault(dish_kind(dish.name), dish)
        if len(chosen) == MOST_SUGGESTIONS:
            break
    return list(chosen.values())
