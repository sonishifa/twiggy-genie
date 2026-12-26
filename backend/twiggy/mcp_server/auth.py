from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

import anyio.to_thread
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken
from sqlalchemy.orm import Session

from twiggy.core.accounts import get_user, require_complete, resolve_token
from twiggy.db import get_engine
from twiggy.models import TokenKind, User

ACCEPTED_KINDS = {TokenKind.MCP, TokenKind.EVAL, TokenKind.SESSION, TokenKind.AGENT}


class TwiggyTokenVerifier:
    async def verify_token(self, token: str) -> AccessToken | None:
        user_id = await anyio.to_thread.run_sync(_find_user_id, token)
        if user_id is None:
            return None
        return AccessToken(token=token, client_id=user_id, scopes=[], subject=user_id)


def _find_user_id(raw_token: str) -> str | None:
    with Session(get_engine()) as session:
        user = resolve_token(session, raw_token, ACCEPTED_KINDS)
        return str(user.id) if user else None


@contextmanager
def signed_in() -> Iterator[tuple[Session, User]]:
    """A transaction and the user whose token made the current tool call."""
    token = get_access_token()
    assert token is not None and token.subject is not None
    with Session(get_engine()) as session, session.begin():
        yield session, require_complete(get_user(session, UUID(token.subject)))
