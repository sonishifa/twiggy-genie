"""Turns a pin on the map into somewhere Twiggy can deliver."""

from pydantic import BaseModel

from twiggy.core.cities import CITY_CENTRES, CITY_RADIUS_KM
from twiggy.core.errors import DomainError
from twiggy.core.eta import distance_km
from twiggy.core.maps import address_at


class Place(BaseModel):
    # Missing when the address service is down, so people can type it instead.
    address: str | None
    city: str


def place_at(lat: float, lng: float) -> Place:
    point = (lat, lng)
    city = min(CITY_CENTRES, key=lambda name: distance_km(point, CITY_CENTRES[name]))
    if distance_km(point, CITY_CENTRES[city]) > CITY_RADIUS_KM:
        raise DomainError("NOT_SERVED", f"Twiggy only delivers in {', '.join(CITY_CENTRES)}")
    return Place(address=address_at(point), city=city)
