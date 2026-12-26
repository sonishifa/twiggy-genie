from collections.abc import Callable
from functools import lru_cache

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session

from twiggy.config import get_settings

MAX_CONNECTIONS = 15


@lru_cache
def get_engine() -> Engine:
    return create_engine(
        get_settings().database_url,
        pool_size=5,
        max_overflow=MAX_CONNECTIONS - 5,
        pool_pre_ping=True,
    )


def run_after_commit(session: Session, action: Callable[[], None]) -> None:
    event.listen(session, "after_commit", lambda _: action(), once=True)
