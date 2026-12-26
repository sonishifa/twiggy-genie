"""Places people order to often, such as Home and Work."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from twiggy.core.accounts import Location
from twiggy.core.errors import DomainError
from twiggy.models import SavedAddress, User

MOST_ADDRESSES = 10


def saved_addresses(session: Session, user: User) -> list[SavedAddress]:
    mine = select(SavedAddress).where(SavedAddress.user_id == user.id)
    return list(session.scalars(mine.order_by(SavedAddress.created_at)))


def save_address(session: Session, user: User, label: str, location: Location) -> SavedAddress:
    """Add an address, or replace the one that already has this label."""
    label = label.strip()
    has_label = func.lower(SavedAddress.label) == label.lower()
    address = session.scalar(select(SavedAddress).where(SavedAddress.user_id == user.id, has_label))
    if address is None:
        if len(saved_addresses(session, user)) >= MOST_ADDRESSES:
            raise DomainError(
                "TOO_MANY_ADDRESSES", f"You can save {MOST_ADDRESSES} addresses. Remove one first."
            )
        address = SavedAddress(user_id=user.id)
        session.add(address)
    address.label = label
    for field, value in location.model_dump(include={"address", "city", "lat", "lng"}).items():
        setattr(address, field, value)
    session.flush()
    return address


def delete_address(session: Session, user: User, address_id: UUID) -> None:
    address = session.get(SavedAddress, address_id)
    if address is None or address.user_id != user.id:
        raise DomainError("NOT_FOUND", "No such address")
    session.delete(address)
    session.flush()
