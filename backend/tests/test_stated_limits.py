import pytest

from twiggy.agent.stated_limits import stated_allergens, stated_max_total


@pytest.mark.parametrize(
    ("text", "limit"),
    [
        ("order something spicy under 300 that arrives in 30 minutes", 300),
        ("dinner below ₹350", 350),
        ("something less than Rs. 1,200", 1200),
        ("max 250 please", 250),
        ("kuch teekha 300 ke andar", 300),
        ("200 se kam", 200),
        ("anything within 30 minutes", None),
        ("under 5 km", None),
        ("order 10 paneer biryanis", None),
        ("make it two", None),
    ],
)
def test_spending_limits_in_messages(text, limit):
    assert stated_max_total(text) == limit


@pytest.mark.parametrize(
    ("text", "allergens"),
    [
        ("something spicy, no peanuts, I'm vegetarian", ["peanut"]),
        ("I am allergic to soy", ["soy"]),
        ("allergic to milk, eggs and prawns", ["dairy", "egg", "shellfish"]),
        ("jain food, gluten free", ["gluten"]),
        ("dinner without dairy under 350", ["dairy"]),
        ("I have a nut allergy", ["peanut", "tree_nut"]),
        ("kuch teekha, moongfali nahi", ["peanut"]),
        ("egg fried rice please", []),
        ("no problem, add the peanut chikki", []),
        ("butter chicken", []),
    ],
)
def test_allergens_in_messages(text, allergens):
    assert stated_allergens([text]) == allergens
