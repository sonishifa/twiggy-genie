import pytest
from sqlalchemy import select

from twiggy.core.accounts import ProfileData, update_profile
from twiggy.core.cart import add_item, view
from twiggy.core.errors import DomainError
from twiggy.core.orders import place, preview, recent
from twiggy.core.usual import usual_dishes
from twiggy.models import Diet, Dish, GroupMember

VEG, CHICKEN, NUTTY = "D0001", "D0002", "D0003"
FRIEND = {"name": "Riya", "diet": "veg", "allergens": ["nuts"]}


@pytest.fixture
def host(db, make_user):
    user = make_user(budget=5000)
    add_item(db, user, CHICKEN)
    return user


@pytest.fixture
def code(client, host, auth_headers):
    return client.post("/api/groups", headers=auth_headers(host)).json()["code"]


@pytest.fixture
def join(client, code):
    def join_group(**changes):
        reply = client.post(f"/api/groups/{code}/members", json=FRIEND | changes)
        assert reply.status_code == 201, reply.text
        return {"Authorization": f"Bearer {reply.json()['token']}"}

    return join_group


@pytest.fixture
def put(client, code):
    def put_dish(friend, dish_id, quantity=1, group=code):
        url = f"/api/groups/{group}/items/{dish_id}"
        return client.put(url, json={"quantity": quantity}, headers=friend)

    return put_dish


def error_code(reply):
    return reply.json()["error"]["code"]


def test_friends_add_dishes_to_the_hosts_cart(db, host, join, put):
    friend = join()
    table = put(friend, VEG, 2).json()
    assert [(line["name"], line["member_name"], line["is_mine"]) for line in table["items"]] == [
        ("Chettinad Chicken", None, False),
        ("Mysore Masala Dosa", "Riya", True),
    ]
    cart = view(db, host)
    assert cart.total == 286 + 343 * 2 == table["total"]
    assert cart.items[1].member_name == "Riya"

    assert len(put(friend, VEG, 0).json()["items"]) == 1


def test_each_dish_is_checked_against_the_person_it_is_for(host, join, put):
    friend = join()
    assert error_code(put(friend, CHICKEN)) == "DIET_CONFLICT"
    assert error_code(put(friend, NUTTY)) == "ALLERGEN_CONFLICT"
    assert put(join(diet="nonveg", allergens=[]), CHICKEN).status_code == 200


def test_the_hosts_own_limits_do_not_apply_to_friends(db, host, join, put):
    profile = ProfileData(address="x", city="Bengaluru", diet=Diet.NONVEG, allergens=["gluten"])
    update_profile(db, host, profile)
    assert put(join(allergens=[]), NUTTY).status_code == 200


def test_friends_dishes_are_checked_again_before_ordering(db, host, join, put):
    put(join(), VEG)
    shown = preview(db, host)
    db.get_one(Dish, VEG).allergens = ["peanut"]
    for action in (lambda: preview(db, host), lambda: place(db, host, shown.confirmation_id)):
        with pytest.raises(DomainError) as error:
            action()
        assert error.value.code == "ALLERGEN_CONFLICT"
        assert "Riya" in error.value.message


def test_allergies_the_host_mentions_in_chat_are_the_hosts(db, host, join, put):
    put(join(allergens=[]), NUTTY)
    assert preview(db, host, avoid_allergens=["nuts"])


def test_a_change_after_the_preview_needs_a_new_one(db, host, join, put):
    shown = preview(db, host)
    put(join(), VEG)
    with pytest.raises(DomainError) as error:
        place(db, host, shown.confirmation_id)
    assert error.value.code == "CART_CHANGED"


def test_only_the_host_can_order_or_see_the_address(client, code, join, put):
    friend = join()
    for method, path in [
        ("POST", "/api/orders/preview"),
        ("POST", "/api/orders"),
        ("GET", "/api/orders"),
        ("GET", "/api/cart"),
        ("GET", "/api/profile"),
    ]:
        reply = client.request(method, path, headers=friend, json={"confirmation_id": "x"})
        assert reply.status_code == 401, path
    for path in ("", "/table", "/menu"):
        assert "12 Test Street" not in client.get(f"/api/groups/{code}{path}", headers=friend).text


def test_a_friends_menu_follows_their_own_diet(client, code, join):
    menu = client.get(f"/api/groups/{code}/menu", headers=join()).json()
    allowed = {dish["id"]: dish["allowed"] for dish in menu["dishes"]}
    assert (allowed[VEG], allowed[CHICKEN], allowed[NUTTY]) == (True, False, False)


def test_a_token_works_only_in_its_own_group(client, db, make_user, auth_headers, join, put):
    other_host = make_user()
    add_item(db, other_host, VEG)
    other = client.post("/api/groups", headers=auth_headers(other_host)).json()["code"]
    assert put(join(), VEG, group=other).status_code == 401
    assert put({}, VEG).status_code == 401


def test_codes_are_unguessable_and_last_two_hours(clock, client, code, join, put):
    assert len(code) >= 12
    assert client.get("/api/groups/abcdefabcdef").status_code == 404
    friend = join()
    clock.advance(minutes=121)
    assert error_code(put(friend, VEG)) == "GROUP_CLOSED"
    assert error_code(client.post(f"/api/groups/{code}/members", json=FRIEND)) == "GROUP_CLOSED"


def test_the_group_closes_when_the_host_orders(client, db, host, code, join, put):
    friend = join()
    put(friend, VEG)
    order = place(db, host, preview(db, host).confirmation_id).order
    db.commit()
    assert order and [item.member_name for item in order.items] == [None, "Riya"]
    assert recent(db, host)[0].items[1].member_name == "Riya"
    assert error_code(put(friend, VEG)) == "GROUP_CLOSED"
    assert client.get(f"/api/groups/{code}").json()["is_open"] is False
    assert [dish.dish_id for dish in usual_dishes(db, host)] == [CHICKEN]


def test_the_host_can_change_a_friends_dish_and_stop_sharing(
    client, db, host, join, put, auth_headers
):
    friend = join()
    put(friend, VEG)
    line = view(db, host).items[1]
    body = {"quantity": 0, "member_id": str(line.member_id)}
    headers = auth_headers(host)
    assert (
        len(client.put(f"/api/cart/items/{VEG}", json=body, headers=headers).json()["items"]) == 1
    )

    assert client.get("/api/groups/mine", headers=headers).json()
    client.delete("/api/groups/mine", headers=headers)
    assert client.get("/api/groups/mine", headers=headers).json() is None
    assert error_code(put(friend, VEG)) == "GROUP_CLOSED"


def test_sharing_twice_gives_the_same_link(client, code, host, auth_headers):
    assert client.post("/api/groups", headers=auth_headers(host)).json()["code"] == code


def test_a_group_needs_a_restaurant_first(client, make_user, auth_headers):
    reply = client.post("/api/groups", headers=auth_headers(make_user()))
    assert error_code(reply) == "EMPTY_CART"


def test_a_group_has_a_size_limit(client, db, code, join):
    for _ in range(10):
        join()
    assert error_code(client.post(f"/api/groups/{code}/members", json=FRIEND)) == "GROUP_FULL"
    assert len(db.scalars(select(GroupMember)).all()) == 10
