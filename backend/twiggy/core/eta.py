from math import asin, ceil, cos, radians, sin, sqrt

from twiggy.core.cities import Coordinates

EARTH_RADIUS_KM = 6371
ROAD_DISTANCE_FACTOR = 1.3
RIDER_SPEED_KMPH = 25


def distance_km(origin: Coordinates, destination: Coordinates) -> float:
    lat1, lng1, lat2, lng2 = map(radians, (*origin, *destination))
    haversine = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lng2 - lng1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * asin(sqrt(haversine))


def eta_minutes(prep_minutes: int, origin: Coordinates, destination: Coordinates) -> int:
    road_km = distance_km(origin, destination) * ROAD_DISTANCE_FACTOR
    return ceil(prep_minutes + road_km / RIDER_SPEED_KMPH * 60)
