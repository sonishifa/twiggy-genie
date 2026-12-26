from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict, StringConstraints

from twiggy.api.deps import AnyUser, RateLimitsDep, SessionDep
from twiggy.core import addresses
from twiggy.core.accounts import Location
from twiggy.core.cities import CITY_CENTRES, Coordinates
from twiggy.core.places import Place, place_at

router = APIRouter(prefix="/api", tags=["places"])


class NewAddress(Location):
    label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]


class AddressView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    label: str
    address: str
    city: str
    lat: float
    lng: float


@router.get("/cities")
def list_cities() -> dict[str, Coordinates]:
    """Where Twiggy delivers, with the middle of each city."""
    return CITY_CENTRES


@router.get("/places")
def read_place(
    lat: Annotated[float, Query(ge=-90, le=90)],
    lng: Annotated[float, Query(ge=-180, le=180)],
    user: AnyUser,
    limits: RateLimitsDep,
) -> Place:
    """The address and city at a pin on the map."""
    limits.places_per_user.check(str(user.id))
    return place_at(lat, lng)


@router.get("/addresses")
def list_addresses(user: AnyUser, session: SessionDep) -> list[AddressView]:
    return [
        AddressView.model_validate(address) for address in addresses.saved_addresses(session, user)
    ]


@router.post("/addresses", status_code=201)
def save_address(body: NewAddress, user: AnyUser, session: SessionDep) -> AddressView:
    return AddressView.model_validate(addresses.save_address(session, user, body.label, body))


@router.delete("/addresses/{address_id}", status_code=204)
def delete_address(address_id: UUID, user: AnyUser, session: SessionDep) -> None:
    addresses.delete_address(session, user, address_id)
