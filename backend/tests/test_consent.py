import pytest

from twiggy.agent.consent import is_clear_yes


@pytest.mark.parametrize(
    "text",
    [
        "yes",
        "Yes!",
        "  YES please. ",
        "confirm",
        "go ahead",
        "yes, go ahead and place the order",
        "place it",
        "ok",
        "👍 yes",
        "haan",
        "haan ji",
        "haan kar do",
        "theek hai, order kar do",
        "हाँ",
        "हां कर दो",
    ],
)
def test_clear_agreement(text):
    assert is_clear_yes(text)


@pytest.mark.parametrize(
    "text",
    [
        "",
        "...",
        "no",
        "not yet",
        "yes?",
        "yes but make it two",
        "yes and add a coke",
        "what is yes",
        "don't place it",
        "do not go ahead",
        "yes no wait",
        "haan lekin spicy kam",
        "nahi",
        "mat karo",
        "cancel",
        "please",
        "👍",
    ],
)
def test_anything_else_is_not_agreement(text):
    assert not is_clear_yes(text)
