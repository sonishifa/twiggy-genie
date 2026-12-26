Coordinates = tuple[float, float]

CITY_CENTRES: dict[str, Coordinates] = {
    "Bengaluru": (12.9680, 77.5871),
    "Chennai": (13.0689, 80.2747),
    "Delhi": (28.6225, 77.2146),
    "Hyderabad": (17.3892, 78.4804),
    "Mumbai": (19.0590, 72.8782),
    "Pune": (18.5116, 73.8745),
}

# How far from a city's centre Twiggy still counts as inside it.
CITY_RADIUS_KM = 50

_OTHER_NAMES = {
    "bangalore": "Bengaluru",
    "bombay": "Mumbai",
    "madras": "Chennai",
    "new delhi": "Delhi",
}
_CITIES_BY_NAME = {city.lower(): city for city in CITY_CENTRES} | _OTHER_NAMES


def resolve_city(name: str) -> str | None:
    return _CITIES_BY_NAME.get(name.strip().lower())
