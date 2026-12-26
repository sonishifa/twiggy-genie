from collections.abc import AsyncIterator, Callable, Iterator
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from twiggy.api.rate_limit import RateLimits, get_client_ip, get_rate_limits
from twiggy.core.accounts import require_complete, resolve_token
from twiggy.core.errors import DomainError
from twiggy.db import MAX_CONNECTIONS, get_engine
from twiggy.models import TokenKind, User

# The rest stay free for Genie and MCP tools, which take a connection without queueing here.
MAX_REQUESTS_USING_DATABASE = MAX_CONNECTIONS - 5


async def wait_for_database(request: Request) -> AsyncIterator[None]:
    """Queue without holding a thread.

    Requests hold a connection between threads, so if waiting ones took every thread, those
    holding connections could never finish.
    """
    async with request.app.state.database_queue:
        yield


def get_session(
    _: Annotated[None, Depends(wait_for_database, scope="function")],
) -> Iterator[Session]:
    """One transaction: commits on success, rolls back on any error."""
    with Session(get_engine()) as session, session.begin():
        yield session


# Function scope commits before the response is sent, so clients can rely on it.
SessionDep = Annotated[Session, Depends(get_session, scope="function")]
RateLimitsDep = Annotated[RateLimits, Depends(get_rate_limits)]
ClientIp = Annotated[str, Depends(get_client_ip)]


def get_raw_token(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
    ],
) -> str:
    if credentials is None:
        raise DomainError("UNAUTHENTICATED", "Send a bearer token")
    return credentials.credentials


RawToken = Annotated[str, Depends(get_raw_token)]


def user_with_token(*kinds: TokenKind) -> Callable[[Session, str], User]:
    def get_user(session: SessionDep, raw_token: RawToken) -> User:
        user = resolve_token(session, raw_token, set(kinds))
        if user is None:
            raise DomainError("UNAUTHENTICATED", "This token is invalid or has expired")
        return user

    return get_user


# Anyone signed in, even before they have said where they are and what they eat.
AnyUser = Annotated[User, Depends(user_with_token(TokenKind.SESSION, TokenKind.EVAL))]


def _get_ready_user(user: AnyUser) -> User:
    return require_complete(user)


CurrentUser = Annotated[User, Depends(_get_ready_user)]
# Browsers stream directly from this server, so they use a short-lived token.
StreamingUser = Annotated[
    User, Depends(user_with_token(TokenKind.STREAM, TokenKind.SESSION, TokenKind.EVAL))
]
