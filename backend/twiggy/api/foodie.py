from fastapi import APIRouter

from twiggy.api.deps import CurrentUser, SessionDep
from twiggy.core.foodie import Foodie, foodie

router = APIRouter(prefix="/api/foodie", tags=["foodie"])


@router.get("")
def read_foodie(user: CurrentUser, session: SessionDep) -> Foodie:
    return foodie(session, user)
