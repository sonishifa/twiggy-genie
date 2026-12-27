import pytest

from twiggy.agent.stated_limits import lasting_max_total, stated_allergens, stated_max_total


@pytest.mark.parametrize(
    ("text", "limit"),
    [
        ("order something spicy under 300 that arrives in 30 minutes", 300),
        ("dinner below ₹350", 350),
        ("something less than Rs. 1,200", 1200),
        ("max 250 please", 250),
        ("kuch teekha 300 ke andar", 300),
        ("200 se kam", 200),
        ("कुछ तीखा 300 रुपये के अंदर", 300),
        ("२०० से कम", 200),
        ("anything within 30 minutes", None),
        ("under 5 km", None),
        ("order 10 paneer biryanis", None),
        ("make it two", None),
    ],
)
def test_spending_limits_in_messages(text, limit):
    assert stated_max_total(text) == limit


def said(text):
    return {"role": "user", "content": text}


PREVIEWED = {"role": "tool", "content": '{"confirmation_id": "abc", "cart": {}}'}
REFUSED = {"role": "tool", "content": '{"ok": false, "error": {"code": "OVER_MAX_TOTAL"}}'}


@pytest.mark.parametrize(
    ("messages", "limit"),
    [
        ([said("a dessert under 150"), said("you pick")], 150),
        ([said("a dessert under 150"), REFUSED, said("something else then")], 150),
        ([said("a dessert under 150"), said("ok, under 200")], 200),
        ([said("a dessert under 150"), PREVIEWED, said("add a biryani too")], None),
        ([said("a dessert under 150"), PREVIEWED, said("under 300 now")], 300),
        ([said("a dessert under 150"), said("a higher price is fine")], None),
        ([said("150 ke andar meetha"), said("thoda zyada chalega")], None),
        ([said("150 ke andar meetha"), said("no limit"), said("you pick")], None),
        ([said("a dosa")], None),
    ],
)
def test_a_spending_limit_lasts_until_a_preview_meets_it(messages, limit):
    assert lasting_max_total(messages) == limit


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
        ("mujhe moongfali se allergy hai", ["peanut"]),
        ("कुछ तीखा, मूंगफली नहीं", ["peanut"]),
        ("मुझे दूध और अंडे से एलर्जी है", ["egg", "dairy"]),
        ("egg fried rice please", []),
        ("no problem, add the peanut chikki", []),
        ("butter chicken", []),
    ],
)
def test_allergens_in_messages(text, allergens):
    assert stated_allergens([text]) == allergens
