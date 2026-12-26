import math
from collections.abc import Callable, Sequence
from difflib import get_close_matches
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, contains_eager, selectinload

from twiggy.core.errors import DomainError
from twiggy.core.eta import eta_minutes
from twiggy.core.safety import (
    allergen_conflicts,
    allergen_warnings,
    blocked_reasons,
    diet_conflict,
    normalise_allergens,
)
from twiggy.core.text import words
from twiggy.core.views import (
    DishMatch,
    DishView,
    Menu,
    MenuDish,
    RestaurantMatch,
    RestaurantView,
    SearchResult,
    SuggestedDish,
)
from twiggy.models import Dish, GroupMember, Profile, Restaurant, User

DISHES_PER_RESTAURANT = 5
SPICY_LEVEL = 3
TYPO_SIMILARITY = 0.82

_SPICY_WORDS = {"spicy", "teekha", "tikha"}
_FILLER_WORDS = set(
    "a an and any anything breakfast dinner dish eat find food for from get give good i in jain "
    "light lunch me meal nice of one order please snack some something the to two under "
    "vegetarian want with".split()
)


DishQuery = Annotated[
    str | None,
    Field(max_length=200, description="Dish or restaurant name, such as 'paneer biryani'"),
]
Cuisine = Annotated[
    str | None, Field(max_length=50, description="Such as Chinese, Biryani, Desserts or Healthy")
]
VegOnly = Annotated[bool, Field(description="Only vegetarian dishes")]
MaxPrice = Annotated[int | None, Field(gt=0, description="Highest price of one dish, in ₹")]
MinSpice = Annotated[
    int | None, Field(ge=0, le=5, description="Mildest allowed: 0 none, 5 hottest")
]
MaxSpice = Annotated[
    int | None, Field(ge=0, le=5, description="Hottest allowed: 0 none, 5 hottest")
]
MinRating = Annotated[float | None, Field(ge=0, le=5, description="Lowest restaurant rating")]
MaxEta = Annotated[int | None, Field(gt=0, description="Longest delivery time, in minutes")]
AvoidAllergens = Annotated[
    list[str],
    AfterValidator(normalise_allergens),
    Field(
        max_length=20,
        description="Allergens the user mentioned in this chat. Profile allergens always apply.",
    ),
]
Limit = Annotated[int, Field(ge=1, le=20, description="Most restaurants to return")]


class SearchFilters(BaseModel):
    query: DishQuery = None
    cuisine: Cuisine = None
    veg_only: VegOnly = False
    max_price: MaxPrice = None
    min_spice: MinSpice = None
    max_spice: MaxSpice = None
    min_rating: MinRating = None
    max_eta_minutes: MaxEta = None
    avoid_allergens: AvoidAllergens = []
    limit: Limit = 10


def search(session: Session, user: User, filters: SearchFilters) -> SearchResult:
    """Find dishes this user can safely eat from open restaurants in their city."""
    profile = user.profile
    allergens = [*profile.allergens, *filters.avoid_allergens]
    dishes = _open_dishes_in(session, profile.city)
    eliminated_by = None
    for name, matches in _filter_steps(filters, profile, allergens, dishes):
        remaining = [dish for dish in dishes if matches(dish)]
        if dishes and not remaining:
            eliminated_by = name
        dishes = remaining

    dishes = _best_first(dishes, profile)
    return SearchResult(
        restaurants=_group_by_restaurant(dishes, profile)[: filters.limit],
        eliminated_by=eliminated_by,
        warnings=allergen_warnings(allergens),
    )


def allowed_dishes(
    session: Session, profile: Profile, avoid_allergens: Sequence[str] = ()
) -> list[Dish]:
    """Everything this person can order now, best first."""
    allergens = [*profile.allergens, *normalise_allergens(avoid_allergens)]
    allowed = [
        dish
        for dish in _open_dishes_in(session, profile.city)
        if not blocked_reasons(dish, profile.diet, allergens)
    ]
    return _best_first(allowed, profile)


def menu(
    session: Session, user: User, restaurant_id: str, member: GroupMember | None = None
) -> Menu:
    """The menu as this user may order from it, or a friend in their group."""
    restaurant = session.get(Restaurant, restaurant_id, options=[selectinload(Restaurant.dishes)])
    if restaurant is None:
        raise DomainError("NOT_FOUND", f"There is no restaurant {restaurant_id}")
    profile = user.profile
    eater = member or profile
    dishes = []
    for dish in restaurant.dishes:
        reasons = blocked_reasons(dish, eater.diet, eater.allergens)
        dishes.append(
            MenuDish(
                **_dish_match(dish, profile).model_dump(),
                allowed=not reasons,
                blocked_reasons=reasons,
            )
        )
    return Menu(
        restaurant=restaurant_view(restaurant),
        dishes=dishes,
        warnings=allergen_warnings(eater.allergens),
    )


def restaurant_view(restaurant: Restaurant) -> RestaurantView:
    """The stored description is untrusted text, so it is replaced, never returned."""
    return RestaurantView(
        id=restaurant.id,
        name=restaurant.name,
        cuisine=restaurant.cuisine,
        city=restaurant.city,
        rating=restaurant.rating,
        is_open=restaurant.is_open,
        open_hours=restaurant.open_hours,
        summary=f"{restaurant.cuisine} restaurant in {restaurant.city}, rated {restaurant.rating}",
    )


def dish_eta(dish: Dish, profile: Profile) -> int:
    restaurant = dish.restaurant
    return eta_minutes(
        dish.prep_minutes, (restaurant.lat, restaurant.lng), (profile.lat, profile.lng)
    )


def suggested_dish(dish: Dish, profile: Profile) -> SuggestedDish:
    return SuggestedDish(
        dish_id=dish.id,
        name=dish.name,
        restaurant_name=dish.restaurant.name,
        price=dish.price,
        eta_minutes=dish_eta(dish, profile),
    )


def _best_first(dishes: list[Dish], profile: Profile) -> list[Dish]:
    """Dishes within the usual budget, if there is one, then the best rated, then the cheapest."""
    budget = profile.budget or math.inf
    return sorted(dishes, key=lambda dish: (dish.price > budget, -dish.rating, dish.price, dish.id))


def _open_dishes_in(session: Session, city: str) -> list[Dish]:
    query = (
        select(Dish)
        .join(Dish.restaurant)
        .where(Restaurant.city == city, Restaurant.is_open)
        .options(contains_eager(Dish.restaurant))
    )
    return list(session.scalars(query))


FilterStep = tuple[str, Callable[[Dish], bool]]


def _filter_steps(
    filters: SearchFilters, profile: Profile, allergens: list[str], dishes: list[Dish]
) -> list[FilterStep]:
    """The requested filters in order, ending with the ones that always apply."""
    steps: list[FilterStep] = []
    min_spice = filters.min_spice
    if filters.query:
        terms = _search_terms(filters.query, dishes)
        if terms & _SPICY_WORDS and min_spice is None:
            min_spice = SPICY_LEVEL
        steps.append(("query", _query_matcher(terms - _SPICY_WORDS)))
    if filters.cuisine:
        cuisine = set(words(filters.cuisine))
        steps.append(("cuisine", lambda dish: cuisine <= set(words(dish.restaurant.cuisine))))
    if filters.veg_only:
        steps.append(("veg_only", lambda dish: dish.veg_type == "veg"))
    if (max_price := filters.max_price) is not None:
        steps.append(("max_price", lambda dish: dish.price <= max_price))
    if min_spice is not None:
        steps.append(("min_spice", lambda dish: dish.spice_level >= min_spice))
    if (max_spice := filters.max_spice) is not None:
        steps.append(("max_spice", lambda dish: dish.spice_level <= max_spice))
    if (min_rating := filters.min_rating) is not None:
        steps.append(("min_rating", lambda dish: dish.restaurant.rating >= min_rating))
    if (max_eta := filters.max_eta_minutes) is not None:
        steps.append(("max_eta_minutes", lambda dish: dish_eta(dish, profile) <= max_eta))
    steps.append(("diet", lambda dish: diet_conflict(dish, profile.diet) is None))
    steps.append(("allergens", lambda dish: not allergen_conflicts(dish, allergens)))
    return steps


def _dish_words(dish: Dish) -> set[str]:
    return set(words(f"{dish.name} {dish.restaurant.cuisine}"))


def _query_matcher(terms: set[str]) -> Callable[[Dish], bool]:
    """Match dishes, or restaurants by two or more words.

    One word is not enough for a restaurant: "Dosa Express" may not serve dosas.
    """
    may_name_restaurant = len(terms) > 1

    def matches(dish: Dish) -> bool:
        return terms <= _dish_words(dish) or (
            may_name_restaurant and terms <= set(words(dish.restaurant.name))
        )

    return matches


def _search_terms(query: str, dishes: list[Dish]) -> set[str]:
    """Correct typos against known words, then drop words that describe no dish."""
    vocabulary = _FILLER_WORDS | _SPICY_WORDS
    for dish in dishes:
        vocabulary |= _dish_words(dish) | set(words(dish.restaurant.name))
    corrected = {_closest_word(word, vocabulary) for word in words(query)}
    return corrected - _FILLER_WORDS


def _closest_word(word: str, vocabulary: set[str]) -> str:
    if word in vocabulary:
        return word
    return next(iter(get_close_matches(word, vocabulary, n=1, cutoff=TYPO_SIMILARITY)), word)


def _dish_match(dish: Dish, profile: Profile) -> DishMatch:
    return DishMatch(
        **DishView.model_validate(dish).model_dump(), eta_minutes=dish_eta(dish, profile)
    )


def _group_by_restaurant(dishes: list[Dish], profile: Profile) -> list[RestaurantMatch]:
    """Group ranked dishes, placing each restaurant by its best dish."""
    grouped: dict[str, list[Dish]] = {}
    for dish in dishes:
        grouped.setdefault(dish.restaurant_id, []).append(dish)
    return [
        RestaurantMatch(
            **restaurant_view(matches[0].restaurant).model_dump(),
            dishes=[_dish_match(dish, profile) for dish in matches[:DISHES_PER_RESTAURANT]],
        )
        for matches in grouped.values()
    ]
