"""Current weather from Open-Meteo, which is free and needs no key."""

import logging
from datetime import datetime, timedelta
from typing import Any, Literal

import httpx2
from pydantic import BaseModel

from twiggy.core import clock
from twiggy.core.cities import CITY_CENTRES

URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT_SECONDS = 2
KEEP_FOR = timedelta(minutes=30)
RETRY_AFTER = timedelta(minutes=5)
COLD_BELOW, HOT_FROM = 18, 32
# WMO weather codes for drizzle, rain, showers and thunderstorms.
_RAIN_CODES = {*range(51, 68), *range(80, 83), *range(95, 100)}

logger = logging.getLogger(__name__)


class Weather(BaseModel):
    temperature: float
    feels: Literal["rainy", "hot", "cold", "pleasant"]


_cache: dict[str, tuple[datetime, Weather | None]] = {}


def current_weather(city: str) -> Weather | None:
    """The city's weather, or None if the service does not answer quickly."""
    now = clock.utc_now()
    if city in _cache and now < _cache[city][0]:
        return _cache[city][1]
    try:
        weather = _describe(_fetch(city))
    except (httpx2.HTTPError, KeyError, ValueError) as error:
        logger.warning("No weather for %s: %s", city, type(error).__name__)
        weather = None
    _cache[city] = (now + (KEEP_FOR if weather else RETRY_AFTER), weather)
    return weather


def _fetch(city: str) -> dict[str, Any]:
    """Only the city centre is sent, never anyone's address."""
    latitude, longitude = CITY_CENTRES[city]
    query = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,weather_code",
    }
    response = httpx2.get(URL, params=query, timeout=TIMEOUT_SECONDS)
    return response.raise_for_status().json()["current"]


def _describe(reading: dict[str, Any]) -> Weather:
    temperature = reading["temperature_2m"]
    if reading["weather_code"] in _RAIN_CODES:
        feels = "rainy"
    elif temperature >= HOT_FROM:
        feels = "hot"
    elif temperature < COLD_BELOW:
        feels = "cold"
    else:
        feels = "pleasant"
    return Weather(temperature=temperature, feels=feels)
