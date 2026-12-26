from twiggy.agent.offers import offered_dishes


def found(*restaurants):
    return {
        "restaurants": [
            {
                "name": name,
                "dishes": [
                    {"id": f"{name} {dish}", "name": dish, "price": 200, "eta_minutes": 30}
                    for dish in dishes
                ],
            }
            for name, dishes in restaurants
        ]
    }


def names(results, reply):
    return [(dish.name, dish.restaurant_name) for dish in offered_dishes(results, reply)]


def test_only_dishes_named_in_the_reply_are_offered_in_that_order():
    results = [found(("Tadka 1", ["Dal Makhani", "Rogan Josh"]), ("Chaat 2", ["Bhel Puri"]))]
    reply = "Try **bhel puri** from Chaat 2 or Dal Makhani from Tadka 1."
    assert names(results, reply) == [("Bhel Puri", "Chaat 2"), ("Dal Makhani", "Tadka 1")]
    assert names(results, "What are you in the mood for?") == []


def test_the_named_restaurant_and_size_win():
    results = [
        found(("Tadka 1", ["Veg Thali", "Veg Thali (Large)"]), ("Chaat 2", ["Veg Thali (Large)"]))
    ]
    assert names(results, "Veg Thali (Large) from Chaat 2") == [("Veg Thali (Large)", "Chaat 2")]
    assert names(results, "How about a Veg Thali?") == [("Veg Thali", "Tadka 1")]


def test_a_dish_inside_a_longer_name_is_not_offered():
    results = [found(("Dosa 1", ["Masala Dosa", "Mysore Masala Dosa"]))]
    assert names(results, "Mysore Masala Dosa it is") == [("Mysore Masala Dosa", "Dosa 1")]


def test_at_most_four_are_offered():
    dishes = ["Idli", "Vada", "Upma", "Poha", "Thali"]
    assert len(names([found(("Tiffin 1", dishes))], ", ".join(dishes))) == 4


def test_blocked_dishes_on_a_menu_are_never_offered():
    menu = {
        "restaurant": {"name": "Tadka 1"},
        "dishes": [
            {"id": "1", "name": "Dal", "price": 1, "eta_minutes": 1, "allowed": True},
            {"id": "2", "name": "Rogan Josh", "price": 1, "eta_minutes": 1, "allowed": False},
        ],
    }
    assert names([menu], "They have Dal and Rogan Josh") == [("Dal", "Tadka 1")]


def test_each_line_is_matched_with_its_own_restaurant_and_price():
    results = [
        found(("Tadka 1", ["Kadai Paneer", "Paneer Masala"]), ("Chaat 2", ["Paneer Masala"])),
        found(("Royal 6", ["Pav Bhaji"])),
    ]
    large = {"id": "large", "name": "Pav Bhaji (Large)", "price": 114, "eta_minutes": 30}
    results[1]["restaurants"][0]["dishes"].insert(0, large)
    reply = "- Paneer Masala at Chaat 2\n- Kadai Paneer at Tadka 1\n- Pav Bhaji, Royal 6, ₹114"
    assert names(results, reply) == [
        ("Paneer Masala", "Chaat 2"),
        ("Kadai Paneer", "Tadka 1"),
        ("Pav Bhaji (Large)", "Royal 6"),
    ]


def test_the_same_dish_from_two_restaurants():
    results = [found(("Tadka 1", ["Dal"]), ("Chaat 2", ["Dal"]))]
    reply = "- Dal from Chaat 2\n- Dal from Tadka 1"
    assert names(results, reply) == [("Dal", "Chaat 2"), ("Dal", "Tadka 1")]


def test_a_restaurant_named_once_covers_the_whole_list():
    results = [found(("Tadka 1", ["Dal"]), ("Chaat 2", ["Dal"]))]
    assert names(results, "From Chaat 2:\n- Dal") == [("Dal", "Chaat 2")]


def test_a_search_that_found_nothing_offers_nothing():
    assert names([{"restaurants": [], "eliminated_by": "query"}], "Sorry, no prawn curry") == []


def test_personal_picks_are_offered_with_their_reason():
    pick = {"dish_id": "1", "name": "Dal", "restaurant_name": "Tadka 1", "price": 1}
    pick |= {"eta_minutes": 1, "because_of": "Kadai Paneer"}
    past = {"usual": [], "orders": [], "picked_for_you": [pick]}
    [offer] = offered_dishes([past], "How about Dal?")
    assert offer.model_dump() == pick
