from collections.abc import Callable, Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session

from twiggy.config import get_settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(
        get_settings().database_url, pool_size=5, max_overflow=10, pool_pre_ping=True
    )


def get_session() -> Iterator[Session]:
    """One transaction: commits on success, rolls back on any error."""
    with Session(get_engine()) as session, session.begin():
        yield session


def run_after_commit(session: Session, action: Callable[[], None]) -> None:
    event.listen(session, "after_commit", lambda _: action(), once=True)
