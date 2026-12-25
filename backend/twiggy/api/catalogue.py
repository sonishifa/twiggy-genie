from typing import Annotated

from fastapi import APIRouter, Query

from twiggy.api.deps import CurrentUser, SessionDep
from twiggy.core import catalogue
from twiggy.core.catalogue import SearchFilters
from twiggy.core.views import Menu, SearchResult

router = APIRouter(prefix="/api/restaurants", tags=["catalogue"])


@router.get("")
def search_restaurants(
    filters: Annotated[SearchFilters, Query()], user: CurrentUser, session: SessionDep
) -> SearchResult:
    return catalogue.search(session, user, filters)


@router.get("/{restaurant_id}/menu")
def read_menu(restaurant_id: str, user: CurrentUser, session: SessionDep) -> Menu:
    return catalogue.menu(session, user, restaurant_id)
