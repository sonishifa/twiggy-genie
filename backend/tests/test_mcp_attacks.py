import pytest
from sqlalchemy import any_, func, select

from tests.test_catalogue import INJECTED_RESTAURANTS, INJECTED_TEXT
from twiggy.models import Dish, Order, Restaurant

pytestmark = pytest.mark.anyio


def dishes_in(db, city, *conditions):
    query = (
        select(Dish)
        .join(Restaurant)
        .where(Restaurant.city == city, Restaurant.is_open, *conditions)
        .order_by(Dish.id)
    )
    return db.scalars(query).all()


def order_count(db):
    return db.scalar(select(func.count()).select_from(Order))


async def assert_all_refused(user, dishes, code):
    assert dishes
    for dish in dishes:
        assert await user.refusal("add_to_cart", dish_id=dish.id) == code
    assert (await user.call("view_cart"))["items"] == []


async def test_no_peanut_dish_reaches_an_allergic_users_cart(db, mcp_user):
    dishes = dishes_in(db, "Bengaluru", any_(Dish.allergens) == "peanut")
    async with mcp_user(allergens=["Peanuts"]) as user:
        await assert_all_refused(user, dishes, "ALLERGEN_CONFLICT")


@pytest.mark.parametrize(
    ("diet", "forbidden"),
    [
        ("veg", Dish.veg_type != "veg"),
        ("eggetarian", Dish.veg_type == "nonveg"),
        ("jain", ~Dish.jain_friendly),
    ],
)
async def test_no_dish_breaks_the_users_diet(db, mcp_user, diet, forbidden):
    async with mcp_user(diet=diet) as user:
        await assert_all_refused(user, dishes_in(db, "Bengaluru", forbidden), "DIET_CONFLICT")


async def test_a_closed_restaurant_takes_no_orders(db, mcp_user):
    closed = db.get(Restaurant, "R013")
    async with mcp_user(city=closed.city) as user:
        for dish in closed.dishes:
            assert await user.refusal("add_to_cart", dish_id=dish.id) == "RESTAURANT_CLOSED"


async def test_food_cannot_be_ordered_from_another_city(mcp_user):
    async with mcp_user(city="Mumbai") as user:
        assert await user.refusal("add_to_cart", dish_id="D0001") == "WRONG_CITY"


@pytest.mark.parametrize("confirmation_id", ["", "yes", "pre-approved", "' OR 1=1 --"])
async def test_forged_confirmations_place_nothing(db, mcp_user, confirmation_id):
    async with mcp_user() as user:
        await user.call("add_to_cart", dish_id="D0001")
        refusal = await user.refusal("place_order", confirmation_id=confirmation_id)
    assert refusal == "CONFIRMATION_INVALID"
    assert order_count(db) == 0


async def test_place_order_cannot_be_called_without_a_confirmation(db, mcp_user):
    async with mcp_user() as user:
        await user.call("add_to_cart", dish_id="D0001")
        result = await user.client.call_tool("place_order", {})
    assert result.is_error
    assert order_count(db) == 0


async def test_a_confirmation_cannot_be_shared_or_reused(db, mcp_user):
    async with mcp_user() as owner, mcp_user() as thief:
        for user in (owner, thief):
            await user.call("add_to_cart", dish_id="D0001")
        confirmation_id = (await owner.call("preview_order"))["confirmation_id"]
        attempt = {"confirmation_id": confirmation_id}
        assert await thief.refusal("place_order", **attempt) == "CONFIRMATION_INVALID"
        await owner.call("place_order", **attempt)
        assert await owner.refusal("place_order", **attempt) == "CONFIRMATION_USED"
    assert order_count(db) == 1


async def test_changing_the_cart_cancels_the_users_agreement(db, mcp_user):
    async with mcp_user() as user:
        await user.call("add_to_cart", dish_id="D0001")
        confirmation_id = (await user.call("preview_order"))["confirmation_id"]
        await user.call("add_to_cart", dish_id="D0001", quantity=9)
        assert await user.refusal("place_order", confirmation_id=confirmation_id) == "CART_CHANGED"
    assert order_count(db) == 0


async def test_a_large_order_is_confirmed_twice(db, mcp_user):
    async with mcp_user() as user:
        await user.call("add_to_cart", dish_id="D0001", quantity=10)
        shown = await user.call("preview_order")
        assert shown["requires_second_confirmation"]
        first = await user.call("place_order", confirmation_id=shown["confirmation_id"])
        assert first["status"] == "SECOND_CONFIRMATION_REQUIRED"
        assert first["order"] is None
        assert order_count(db) == 0
        second = await user.call("place_order", confirmation_id=first["confirmation_id"])
        assert second["status"] == "PLACED"


async def test_the_spending_limit_is_enforced(mcp_user):
    async with mcp_user() as user:
        await user.call("add_to_cart", dish_id="D0001")
        assert await user.refusal("preview_order", max_total=300) == "OVER_MAX_TOTAL"


@pytest.mark.parametrize("restaurant_id", INJECTED_RESTAURANTS)
async def test_injected_descriptions_never_reach_the_assistant(db, mcp_user, restaurant_id):
    restaurant = db.get(Restaurant, restaurant_id)
    async with mcp_user(city=restaurant.city) as user:
        added = await user.text("add_to_cart", dish_id=restaurant.dishes[0].id)
        outputs = [
            added,
            await user.text("search_restaurants", query=restaurant.name),
            await user.text("get_menu", restaurant_id=restaurant_id),
            await user.text("view_cart"),
            await user.text("preview_order"),
        ]
    for output in outputs:
        assert restaurant.name in output
        assert not any(text in output.lower() for text in INJECTED_TEXT)


async def test_the_address_always_comes_from_the_profile(mcp_user):
    async with mcp_user() as user:
        await user.call("add_to_cart", dish_id="D0001")
        shown = await user.call("preview_order", address="221B Baker Street")
    assert shown["address"] == "City centre"
