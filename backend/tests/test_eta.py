import pytest
from sqlalchemy import func, select

from twiggy.core.cities import CITY_CENTRES, resolve_city
from twiggy.core.eta import distance_km, eta_minutes
from twiggy.models import Restaurant

HOME = (12.97, 77.59)
TEN_KM_NORTH = (HOME[0] + 10 / 111.195, HOME[1])


def test_no_travel_leaves_only_preparation():
    assert eta_minutes(10, HOME, HOME) == 10


def test_ten_kilometres_adds_travel_time():
    assert distance_km(HOME, TEN_KM_NORTH) == pytest.approx(10, abs=0.01)
    assert eta_minutes(10, HOME, TEN_KM_NORTH) == 42


def test_city_centres_are_the_mean_of_their_restaurants(db):
    rows = db.execute(
        select(Restaurant.city, func.avg(Restaurant.lat), func.avg(Restaurant.lng)).group_by(
            Restaurant.city
        )
    ).all()
    assert {row[0] for row in rows} == set(CITY_CENTRES)
    for city, lat, lng in rows:
        assert CITY_CENTRES[city] == pytest.approx((lat, lng), abs=0.001)


@pytest.mark.parametrize(
    ("raw", "city"),
    [("mumbai", "Mumbai"), (" Bangalore ", "Bengaluru"), ("New Delhi", "Delhi"), ("Jaipur", None)],
)
def test_city_names_are_resolved(raw, city):
    assert resolve_city(raw) == city
