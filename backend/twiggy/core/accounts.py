import hashlib
import secrets
from datetime import timedelta
from typing import Annotated, Any, Self
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)
from sqlalchemy import delete, exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from twiggy.core import clock
from twiggy.core.cart import empty_cart
from twiggy.core.cities import CITY_CENTRES, resolve_city
from twiggy.core.errors import DomainError
from twiggy.core.eta import distance_km
from twiggy.core.safety import normalise_allergens
from twiggy.models import Cart, Diet, Profile, Token, TokenKind, User

CITY_RADIUS_KM = 50
TOKEN_LIFETIMES = {
    TokenKind.SESSION: timedelta(days=7),
    TokenKind.MCP: timedelta(days=90),
    TokenKind.STREAM: timedelta(minutes=10),
    TokenKind.AGENT: timedelta(minutes=10),
    TokenKind.EVAL: timedelta(days=7),
}

_hasher = PasswordHasher()
# Checked when an email is unknown, so both kinds of failed login take equally long.
_UNKNOWN_USER_HASH = _hasher.hash(secrets.token_urlsafe())


def _known_city(name: str) -> str:
    city = resolve_city(name)
    if city is None:
        raise ValueError(f"Twiggy delivers in {', '.join(CITY_CENTRES)}")
    return city


Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
City = Annotated[
    str, AfterValidator(_known_city), Field(json_schema_extra={"enum": list(CITY_CENTRES)})
]
Allergens = Annotated[list[str], AfterValidator(normalise_allergens), Field(max_length=20)]
Email = Annotated[EmailStr, AfterValidator(str.lower)]


class Location(BaseModel):
    address: Text
    city: City
    lat: float | None = None
    lng: float | None = None

    @model_validator(mode="after")
    def locate(self) -> Self:
        """Use the city centre unless a precise location inside the city is given."""
        centre = CITY_CENTRES[self.city]
        if self.lat is None or self.lng is None:
            self.lat, self.lng = centre
        elif distance_km((self.lat, self.lng), centre) > CITY_RADIUS_KM:
            raise ValueError(f"That location is not in {self.city}")
        return self


class ProfileData(Location):
    model_config = ConfigDict(from_attributes=True)

    name: Text = "Guest"
    diet: Diet
    allergens: Allergens = []
    budget: int | None = Field(default=None, gt=0, le=100_000)


class SavedProfile(BaseModel):
    """A profile that may still be missing its location and diet."""

    model_config = ConfigDict(from_attributes=True)

    name: str
    address: str | None
    city: str | None
    lat: float | None
    lng: float | None
    diet: Diet | None
    allergens: list[str]
    budget: int | None


def create_user(session: Session, **profile: Any) -> User:
    user = User(profile=Profile(**profile))
    session.add_all([user, Cart(user=user)])
    session.flush()
    return user


def sign_up(session: Session, name: str, email: str, password: str) -> User:
    user = create_user(session, name=name, allergens=[])
    user.email = email
    user.password_hash = _hasher.hash(password)
    try:
        session.flush()
    except IntegrityError:
        raise DomainError("EMAIL_TAKEN", "An account with this email already exists") from None
    return user


def log_in(session: Session, email: str, password: str) -> User:
    user = session.scalar(select(User).where(User.email == email))
    stored_hash = user.password_hash if user else None
    try:
        _hasher.verify(stored_hash or _UNKNOWN_USER_HASH, password)
    except VerifyMismatchError:
        user = None
    if user is None:
        raise DomainError("INVALID_CREDENTIALS", "Email or password is incorrect")
    return user


def get_user(session: Session, user_id: UUID) -> User:
    return session.get_one(User, user_id, options=[joinedload(User.profile)])


def require_complete(user: User) -> User:
    """Without a diet and a location, no dish can be checked."""
    if user.profile.diet is None or user.profile.city is None:
        raise DomainError(
            "PROFILE_INCOMPLETE", "Set your delivery location and diet on the Twiggy website first"
        )
    return user


def update_profile(session: Session, user: User, changes: Location) -> Profile:
    """Save a new location or a whole profile. A cart cannot follow its owner to another city."""
    if changes.city != user.profile.city:
        empty_cart(session, user)
    for field, value in changes.model_dump().items():
        setattr(user.profile, field, value)
    return user.profile


def issue_token(session: Session, user_id: UUID, kind: TokenKind) -> str:
    now = clock.utc_now()
    session.execute(delete(Token).where(Token.user_id == user_id, Token.expires_at <= now))
    raw_token = secrets.token_urlsafe(32)
    session.add(
        Token(
            token_hash=hash_token(raw_token),
            user_id=user_id,
            kind=kind,
            expires_at=now + TOKEN_LIFETIMES[kind],
        )
    )
    session.flush()
    return raw_token


def resolve_token(session: Session, raw_token: str, kinds: set[TokenKind]) -> User | None:
    return session.scalar(
        select(User)
        .join(Token)
        .where(
            Token.token_hash == hash_token(raw_token),
            Token.kind.in_(kinds),
            Token.expires_at > clock.utc_now(),
        )
        .options(joinedload(User.profile))
    )


def has_token(session: Session, user_id: UUID, kind: TokenKind) -> bool:
    live = (
        Token.user_id == user_id,
        Token.kind == kind,
        Token.expires_at > clock.utc_now(),
    )
    return session.scalar(select(exists().where(*live))) is True


def revoke_token(session: Session, raw_token: str) -> None:
    session.execute(delete(Token).where(Token.token_hash == hash_token(raw_token)))


def revoke_tokens(session: Session, user_id: UUID, kind: TokenKind) -> None:
    session.execute(delete(Token).where(Token.user_id == user_id, Token.kind == kind))


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode()).hexdigest()
