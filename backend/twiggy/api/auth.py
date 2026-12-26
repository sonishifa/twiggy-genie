from fastapi import APIRouter
from pydantic import BaseModel, Field

from twiggy.api.deps import AnyUser, ClientIp, CurrentUser, RateLimitsDep, RawToken, SessionDep
from twiggy.core.accounts import (
    City,
    Email,
    Location,
    ProfileData,
    SavedProfile,
    Text,
    create_user,
    has_token,
    issue_token,
    log_in,
    revoke_token,
    revoke_tokens,
    sign_up,
    update_profile,
)
from twiggy.models import TokenKind

router = APIRouter(prefix="/api", tags=["accounts"])


class Credentials(BaseModel):
    email: Email
    password: str = Field(min_length=8, max_length=128)


class SignupRequest(Credentials):
    name: Text


class EvalProfile(ProfileData):
    address: Text = "City centre"
    city: City = "Bengaluru"


class TokenResponse(BaseModel):
    token: str


class TokenStatus(BaseModel):
    active: bool


@router.post("/auth/signup", status_code=201)
def signup(body: SignupRequest, session: SessionDep) -> TokenResponse:
    user = sign_up(session, body.name, body.email, body.password)
    return TokenResponse(token=issue_token(session, user.id, TokenKind.SESSION))


@router.post("/auth/login")
def login(
    body: Credentials, session: SessionDep, limits: RateLimitsDep, ip: ClientIp
) -> TokenResponse:
    limits.login_per_ip.check(ip)
    limits.login_per_email.check(body.email)
    user = log_in(session, body.email, body.password)
    return TokenResponse(token=issue_token(session, user.id, TokenKind.SESSION))


@router.post("/auth/logout", status_code=204)
def logout(session: SessionDep, raw_token: RawToken) -> None:
    revoke_token(session, raw_token)


@router.get("/profile")
def read_profile(user: AnyUser) -> SavedProfile:
    return SavedProfile.model_validate(user.profile)


@router.put("/profile")
def replace_profile(body: ProfileData, user: AnyUser, session: SessionDep) -> SavedProfile:
    return SavedProfile.model_validate(update_profile(session, user, body))


@router.put("/profile/location")
def change_location(body: Location, user: CurrentUser, session: SessionDep) -> SavedProfile:
    return SavedProfile.model_validate(update_profile(session, user, body))


@router.get("/tokens/mcp")
def read_mcp_token_status(user: AnyUser, session: SessionDep) -> TokenStatus:
    return TokenStatus(active=has_token(session, user.id, TokenKind.MCP))


@router.post("/tokens/mcp", status_code=201)
def create_mcp_token(user: AnyUser, session: SessionDep) -> TokenResponse:
    revoke_tokens(session, user.id, TokenKind.MCP)
    return TokenResponse(token=issue_token(session, user.id, TokenKind.MCP))


@router.delete("/tokens/mcp", status_code=204)
def delete_mcp_token(user: AnyUser, session: SessionDep) -> None:
    revoke_tokens(session, user.id, TokenKind.MCP)


@router.post("/tokens/stream", status_code=201)
def create_stream_token(user: AnyUser, session: SessionDep) -> TokenResponse:
    return TokenResponse(token=issue_token(session, user.id, TokenKind.STREAM))


@router.post("/eval/token")
def create_eval_token(
    body: EvalProfile, session: SessionDep, limits: RateLimitsDep, ip: ClientIp
) -> TokenResponse:
    """Create a throwaway user for automated tests."""
    limits.eval_token_per_ip.check(ip)
    user = create_user(session, **body.model_dump())
    return TokenResponse(token=issue_token(session, user.id, TokenKind.EVAL))
