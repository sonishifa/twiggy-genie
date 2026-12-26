import pytest

from twiggy.core.accounts import Location
from twiggy.core.addresses import MOST_ADDRESSES, delete_address, save_address, saved_addresses
from twiggy.core.errors import DomainError
from twiggy.core.places import place_at

MG_ROAD = (12.9756, 77.6066)
NOMINATIM_REPLY = {
    "address": {
        "house_number": "12",
        "road": "Mahatma Gandhi Road",
        "suburb": "Ashok Nagar",
        "city": "Bengaluru",
        "postcode": "560001",
    }
}


def location(address="12 MG Road", city="Bengaluru"):
    return Location(address=address, city=city)


def test_a_pin_becomes_a_short_address_and_a_city(maps):
    maps.address.side_effect = None
    maps.address.return_value = NOMINATIM_REPLY
    place = place_at(*MG_ROAD)
    assert place.city == "Bengaluru"
    assert place.address == "12, Mahatma Gandhi Road, Ashok Nagar, 560001"


def test_the_city_is_still_known_when_the_address_service_is_down(maps):
    place = place_at(*MG_ROAD)
    assert (place.city, place.address) == ("Bengaluru", None)


def test_a_pin_outside_every_city_is_refused_without_asking_the_service(maps):
    with pytest.raises(DomainError) as refused:
        place_at(15.4909, 73.8278)
    assert refused.value.code == "NOT_SERVED"
    assert not maps.address.called


def test_places_over_http(client, make_user, auth_headers, maps):
    headers = auth_headers(make_user())
    reply = client.get("/api/places", params={"lat": 12.97, "lng": 77.6}, headers=headers)
    assert reply.json() == {"address": None, "city": "Bengaluru"}
    assert client.get("/api/places", params={"lat": 12.97, "lng": 77.6}).status_code == 401
    assert (
        client.get("/api/places", params={"lat": 200, "lng": 77.6}, headers=headers).status_code
        == 422
    )


def test_cities_are_public(client):
    cities = client.get("/api/cities").json()
    assert len(cities) == 6
    assert cities["Pune"] == [18.5116, 73.8745]


def test_saving_a_label_again_replaces_its_address(db, make_user):
    user = make_user()
    save_address(db, user, "Home", location())
    save_address(db, user, " home ", location("9 Hill Road", "Mumbai"))
    save_address(db, user, "Work", location())
    assert [(a.label, a.address, a.city) for a in saved_addresses(db, user)] == [
        ("home", "9 Hill Road", "Mumbai"),
        ("Work", "12 MG Road", "Bengaluru"),
    ]


def test_there_is_a_limit_on_saved_addresses(db, make_user):
    user = make_user()
    for number in range(MOST_ADDRESSES):
        save_address(db, user, f"Place {number}", location())
    save_address(db, user, "Place 0", location("Changed"))
    with pytest.raises(DomainError) as refused:
        save_address(db, user, "One more", location())
    assert refused.value.code == "TOO_MANY_ADDRESSES"


def test_addresses_belong_to_one_user(db, make_user):
    owner, stranger = make_user(), make_user()
    home = save_address(db, owner, "Home", location())
    assert saved_addresses(db, stranger) == []
    with pytest.raises(DomainError) as refused:
        delete_address(db, stranger, home.id)
    assert refused.value.code == "NOT_FOUND"
    delete_address(db, owner, home.id)
    assert saved_addresses(db, owner) == []


def test_addresses_over_http(client, make_user, auth_headers):
    headers = auth_headers(make_user())
    body = {"label": "Hotel", "address": "9 Hill Road", "city": "Mumbai"}
    saved = client.post("/api/addresses", json=body, headers=headers)
    assert saved.status_code == 201
    assert client.get("/api/addresses", headers=headers).json() == [saved.json()]
    path = f"/api/addresses/{saved.json()['id']}"
    assert client.delete(path, headers=headers).status_code == 204
    assert client.get("/api/addresses", headers=headers).json() == []
