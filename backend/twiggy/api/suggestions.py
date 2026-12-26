from fastapi import APIRouter

from twiggy.api.deps import CurrentUser, SessionDep
from twiggy.core.suggestions import Suggestions, suggest

router = APIRouter(prefix="/api/suggestions", tags=["suggestions"])


@router.get("")
def read_suggestions(user: CurrentUser, session: SessionDep) -> Suggestions:
    return suggest(session, user)
