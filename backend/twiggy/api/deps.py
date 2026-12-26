from collections.abc import Callable
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from twiggy.api.rate_limit import RateLimits, get_client_ip, get_rate_limits
from twiggy.core.accounts import resolve_token
from twiggy.core.errors import DomainError
from twiggy.db import get_session
from twiggy.models import TokenKind, User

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


CurrentUser = Annotated[User, Depends(user_with_token(TokenKind.SESSION, TokenKind.EVAL))]
# Browsers stream directly from this server, so they use a short-lived token.
StreamingUser = Annotated[
    User, Depends(user_with_token(TokenKind.STREAM, TokenKind.SESSION, TokenKind.EVAL))
]
