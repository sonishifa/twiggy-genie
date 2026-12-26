import pytest

from twiggy.core.cart import add_item
from twiggy.core.orders import preview
from twiggy.models import GroupMember, GroupSession

DOSA = "D0001"


@pytest.fixture
def checks(db, make_user):
    def preview_dosa(max_total=None, avoid_allergens=(), **profile):
        user = make_user(**profile)
        add_item(db, user, DOSA)
        return preview(db, user, max_total, avoid_allergens).checks

    return preview_dosa


def test_a_preview_lists_what_was_checked(checks):
    assert checks(diet="veg", allergens=["peanut"], budget=500) == [
        "Veg",
        "No peanut",
        "Within your ₹500 budget",
    ]


def test_limits_from_the_chat_are_listed(checks):
    found = checks(max_total=400, avoid_allergens=["peanuts"], diet="nonveg", budget=500)
    assert found == ["No peanut", "Within ₹400"]


def test_nothing_unproven_is_listed(checks):
    """The menu has no label for fish, and this order is over the usual budget."""
    assert checks(diet="nonveg", allergens=["fish"], budget=100) == []


def test_a_group_order_is_checked_for_each_person(db, make_user):
    host = make_user(diet="veg", allergens=["peanut"], budget=None)
    group = GroupSession(host_id=host.id, code="code", expires_at=host.created_at)
    friend = GroupMember(name="Riya", diet="nonveg", allergens=[], token_hash="hash", group=group)
    db.add(friend)
    db.flush()
    add_item(db, host, DOSA)
    add_item(db, host, "D0002", member=friend)
    assert preview(db, host).checks == ["Each person's diet and allergies"]
