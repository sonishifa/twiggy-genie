from datetime import datetime, timedelta, timezone
from enum import StrEnum

INDIA = timezone(timedelta(hours=5, minutes=30))


class MealPeriod(StrEnum):
    BREAKFAST = "breakfast"
    LUNCH = "lunch"
    SNACK = "snack"
    DINNER = "dinner"
    LATE_NIGHT = "late_night"


_STARTS = [
    (23, MealPeriod.LATE_NIGHT),
    (19, MealPeriod.DINNER),
    (16, MealPeriod.SNACK),
    (11, MealPeriod.LUNCH),
    (5, MealPeriod.BREAKFAST),
    (0, MealPeriod.LATE_NIGHT),
]


def meal_period(now: datetime) -> MealPeriod:
    hour = now.astimezone(INDIA).hour
    return next(period for start, period in _STARTS if hour >= start)
