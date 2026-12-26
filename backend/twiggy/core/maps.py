"""Addresses and roads from OpenStreetMap services, which are free and need no key.

Both are optional: when a service does not answer quickly, the caller gets None.
"""

import logging
from typing import Any

import httpx2

from twiggy.core.cities import Coordinates

ADDRESS_URL = "https://nominatim.openstreetmap.org/reverse"
ROUTE_URL = "https://router.project-osrm.org/route/v1/driving"
HEADERS = {"User-Agent": "twiggy-genie-demo"}
TIMEOUT_SECONDS = 3
_ADDRESS_PARTS = ("house_number", "road", "neighbourhood", "suburb", "postcode")

logger = logging.getLogger(__name__)


def address_at(point: Coordinates) -> str | None:
    try:
        parts = _fetch_address(point)["address"]
    except (httpx2.HTTPError, KeyError, ValueError) as error:
        logger.warning("No address for a pin: %s", type(error).__name__)
        return None
    return ", ".join(parts[part] for part in _ADDRESS_PARTS if part in parts) or None


def road_between(origin: Coordinates, destination: Coordinates) -> list[list[float]] | None:
    """Points along the road, each as latitude and longitude."""
    try:
        return _fetch_route(origin, destination)
    except (httpx2.HTTPError, KeyError, IndexError, ValueError) as error:
        logger.warning("No road for a delivery: %s", type(error).__name__)
        return None


def _fetch_address(point: Coordinates) -> dict[str, Any]:
    query = {"format": "jsonv2", "lat": point[0], "lon": point[1], "accept-language": "en"}
    return _get(ADDRESS_URL, query)


def _fetch_route(origin: Coordinates, destination: Coordinates) -> list[list[float]]:
    ends = ";".join(f"{lng},{lat}" for lat, lng in (origin, destination))
    reply = _get(f"{ROUTE_URL}/{ends}", {"overview": "full", "geometries": "geojson"})
    return [[lat, lng] for lng, lat in reply["routes"][0]["geometry"]["coordinates"]]


def _get(url: str, query: dict[str, Any]) -> dict[str, Any]:
    response = httpx2.get(url, params=query, headers=HEADERS, timeout=TIMEOUT_SECONDS)
    return response.raise_for_status().json()
