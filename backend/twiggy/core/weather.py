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
COLD_BELOW, COOL_BELOW, HOT_FROM = 18, 26, 32
WINTER_MONTHS = {11, 12, 1, 2}

type Feels = Literal["rainy", "hot", "cold", "cool", "pleasant"]
type Sky = Literal["clear", "cloudy", "foggy", "rainy", "stormy"]

# WMO weather codes. Drizzle, rain and showers all count as rain.
_SKIES: dict[Sky, set[int]] = {
    "clear": {0, 1},
    "foggy": {45, 48},
    "rainy": {*range(51, 68), *range(80, 83)},
    "stormy": {*range(95, 100)},
}

logger = logging.getLogger(__name__)


class Weather(BaseModel):
    temperature: float
    feels: Feels
    sky: Sky
    is_day: bool


_cache: dict[str, tuple[datetime, Weather | None]] = {}


def current_weather(city: str) -> Weather | None:
    """The city's weather, or None if the service does not answer quickly."""
    now = clock.utc_now()
    if city in _cache and now < _cache[city][0]:
        return _cache[city][1]
    try:
        weather = _describe(_fetch(city), now)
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
        "current": "temperature_2m,weather_code,is_day",
    }
    response = httpx2.get(URL, params=query, timeout=TIMEOUT_SECONDS)
    return response.raise_for_status().json()["current"]


def _describe(reading: dict[str, Any], now: datetime) -> Weather:
    temperature = reading["temperature_2m"]
    sky = _sky(reading["weather_code"])
    return Weather(
        temperature=temperature,
        feels=_feels(temperature, sky, now),
        sky=sky,
        is_day=reading["is_day"],
    )


def _sky(code: int) -> Sky:
    for sky, codes in _SKIES.items():
        if code in codes:
            return sky
    return "cloudy"


def _feels(temperature: float, sky: Sky, now: datetime) -> Feels:
    if sky in ("rainy", "stormy"):
        return "rainy"
    if temperature >= HOT_FROM:
        return "hot"
    if temperature < COLD_BELOW:
        return "cold"
    # The same 24°C feels like winter in December and like relief in June.
    if temperature < COOL_BELOW and now.month in WINTER_MONTHS:
        return "cool"
    return "pleasant"
