"""Current weather from two free services that need no key.

Open-Meteo limits each address, and a free host shares its address with strangers.
MET Norway answers whenever Open-Meteo refuses.
"""

import logging
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any, Literal

import httpx2
from pydantic import BaseModel

from twiggy.core import clock
from twiggy.core.cities import CITY_CENTRES
from twiggy.core.maps import HEADERS
from twiggy.core.meals import INDIA

URL = "https://api.open-meteo.com/v1/forecast"
BACKUP_URL = "https://api.met.no/weatherapi/locationforecast/2.0/compact"
TIMEOUT_SECONDS = 2
KEEP_FOR = timedelta(minutes=30)
RETRY_AFTER = timedelta(minutes=5)
COLD_BELOW, COOL_BELOW, HOT_FROM = 18, 26, 32
WINTER_MONTHS = {11, 12, 1, 2}
DAY_HOURS = range(6, 18)

type Feels = Literal["rainy", "hot", "cold", "cool", "pleasant"]
type Sky = Literal["clear", "cloudy", "foggy", "rainy", "stormy"]

# WMO weather codes. Drizzle, rain and showers all count as rain.
_SKIES: dict[Sky, set[int]] = {
    "clear": {0, 1},
    "foggy": {45, 48},
    "rainy": {*range(51, 68), *range(80, 83)},
    "stormy": {*range(95, 100)},
}
# Words in MET Norway's symbols. The first match wins, as "rainandthunder" is a storm.
_SYMBOLS: dict[str, Sky] = {
    "thunder": "stormy",
    "rain": "rainy",
    "sleet": "rainy",
    "fog": "foggy",
    "clearsky": "clear",
    "fair": "clear",
}

logger = logging.getLogger(__name__)


class Weather(BaseModel):
    temperature: float
    feels: Feels
    sky: Sky
    is_day: bool
    source: Literal["Open-Meteo", "MET Norway"]


_cache: dict[str, tuple[datetime, Weather | None]] = {}


def current_weather(city: str) -> Weather | None:
    """The city's weather, or None if neither service answers quickly."""
    now = clock.utc_now()
    if city in _cache and now < _cache[city][0]:
        return _cache[city][1]
    weather = _ask(_open_meteo, city, now) or _ask(_met_norway, city, now)
    _cache[city] = (now + (KEEP_FOR if weather else RETRY_AFTER), weather)
    return weather


def _ask(service: Callable[[str, datetime], Weather], city: str, now: datetime) -> Weather | None:
    try:
        return service(city, now)
    except (httpx2.HTTPError, KeyError, IndexError, ValueError) as error:
        logger.warning("No weather for %s from %s: %r", city, service.__name__, error)
        return None


def _open_meteo(city: str, now: datetime) -> Weather:
    reading = _fetch(city)
    temperature, sky = reading["temperature_2m"], _sky(reading["weather_code"])
    return Weather(
        temperature=temperature,
        feels=_feels(temperature, sky, now),
        sky=sky,
        is_day=reading["is_day"],
        source="Open-Meteo",
    )


def _met_norway(city: str, now: datetime) -> Weather:
    reading = _fetch_backup(city)
    temperature = reading["instant"]["details"]["air_temperature"]
    # Such as "clearsky_night". Symbols without a sun or moon leave out the second part.
    symbol, _, light = reading["next_1_hours"]["summary"]["symbol_code"].partition("_")
    sky = _sky_in(symbol)
    return Weather(
        temperature=temperature,
        feels=_feels(temperature, sky, now),
        sky=sky,
        is_day=light == "day" if light else now.astimezone(INDIA).hour in DAY_HOURS,
        source="MET Norway",
    )


def _fetch(city: str) -> dict[str, Any]:
    latitude, longitude = CITY_CENTRES[city]
    query = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,weather_code,is_day",
    }
    return _get(URL, query)["current"]


def _fetch_backup(city: str) -> dict[str, Any]:
    latitude, longitude = CITY_CENTRES[city]
    forecast = _get(BACKUP_URL, {"lat": latitude, "lon": longitude})
    return forecast["properties"]["timeseries"][0]["data"]


def _get(url: str, query: dict[str, Any]) -> dict[str, Any]:
    """Only the city centre is sent, never anyone's address."""
    response = httpx2.get(url, params=query, headers=HEADERS, timeout=TIMEOUT_SECONDS)
    return response.raise_for_status().json()


def _sky(code: int) -> Sky:
    for sky, codes in _SKIES.items():
        if code in codes:
            return sky
    return "cloudy"


def _sky_in(symbol: str) -> Sky:
    for word, sky in _SYMBOLS.items():
        if word in symbol:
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
