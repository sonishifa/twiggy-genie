"""Group orders: friends join with a link and add dishes to the host's cart."""

import secrets
from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, joinedload

from twiggy.core import catalogue, clock
from twiggy.core.accounts import hash_token
from twiggy.core.cart import add_item, find_line, load_cart, set_quantity
from twiggy.core.errors import DomainError
from twiggy.core.views import GroupInvite, GroupLine, GroupSummary, GroupTable, Menu
from twiggy.models import Cart, GroupMember, GroupSession, User

GROUP_LIFETIME = timedelta(hours=2)
MAX_MEMBERS = 10


def open_group(session: Session, host: User) -> GroupInvite:
    """Start sharing the host's cart, or return the link already being shared."""
    if invite := current_invite(session, host):
        return invite
    if not load_cart(session, host).items:
        raise DomainError("EMPTY_CART", "Add a dish first, so friends know which restaurant it is")
    group = GroupSession(
        host_id=host.id,
        code=secrets.token_urlsafe(12),
        expires_at=clock.utc_now() + GROUP_LIFETIME,
    )
    session.add(group)
    return GroupInvite(code=group.code, expires_at=group.expires_at)


def current_invite(session: Session, host: User) -> GroupInvite | None:
    group = session.scalar(
        select(GroupSession).where(
            GroupSession.host_id == host.id, GroupSession.expires_at > clock.utc_now()
        )
    )
    return GroupInvite(code=group.code, expires_at=group.expires_at) if group else None


def close_groups(session: Session, host: User) -> None:
    """Friends can no longer change the cart. Dishes they already added stay."""
    now = clock.utc_now()
    session.execute(
        update(GroupSession)
        .where(GroupSession.host_id == host.id, GroupSession.expires_at > now)
        .values(expires_at=now)
    )


def summary(session: Session, code: str) -> GroupSummary:
    """What anyone with the link may see before joining."""
    group = _find_group(session, code)
    restaurant = _load_host_cart(session, group).restaurant
    return GroupSummary(
        host_name=group.host.profile.name,
        restaurant_name=restaurant.name if restaurant else None,
        is_open=_is_open(group),
    )


def join(session: Session, code: str, name: str, diet: str, allergens: list[str]) -> str:
    """Add a friend and return the token that identifies them in this group."""
    group = _find_group(session, code, lock=True)
    _require_open(group)
    members = select(func.count()).where(GroupMember.group_id == group.id)
    if (session.scalar(members) or 0) >= MAX_MEMBERS:
        raise DomainError("GROUP_FULL", f"This group already has {MAX_MEMBERS} friends")
    raw_token = secrets.token_urlsafe(32)
    session.add(
        GroupMember(
            group_id=group.id,
            name=name,
            diet=diet,
            allergens=allergens,
            token_hash=hash_token(raw_token),
        )
    )
    return raw_token


def member_for(session: Session, code: str, raw_token: str) -> GroupMember | None:
    return session.scalar(
        select(GroupMember)
        .join(GroupMember.group)
        .where(GroupSession.code == code, GroupMember.token_hash == hash_token(raw_token))
        .options(
            joinedload(GroupMember.group).joinedload(GroupSession.host).joinedload(User.profile)
        )
    )


def table(session: Session, member: GroupMember) -> GroupTable:
    """The shared cart as a friend sees it, without the host's address or budget."""
    cart = _load_host_cart(session, member.group)
    is_open = _is_open(member.group)
    lines = cart.items if is_open else []
    return GroupTable(
        host_name=member.group.host.profile.name,
        restaurant_name=cart.restaurant.name if cart.restaurant else None,
        is_open=is_open,
        items=[
            GroupLine(
                dish_id=line.dish_id,
                name=line.dish.name,
                quantity=line.quantity,
                subtotal=line.dish.price * line.quantity,
                member_name=line.member.name if line.member else None,
                is_mine=line.member_id == member.id,
            )
            for line in lines
        ],
        total=sum(line.dish.price * line.quantity for line in lines),
    )


def member_menu(session: Session, member: GroupMember) -> Menu:
    _require_open(member.group)
    cart = _load_host_cart(session, member.group)
    if cart.restaurant_id is None:
        raise DomainError("NO_RESTAURANT", "The host has not picked a restaurant yet")
    return catalogue.menu(session, member.group.host, cart.restaurant_id, member)


def set_member_quantity(
    session: Session, member: GroupMember, dish_id: str, quantity: int
) -> GroupTable:
    """Set how many of a dish this friend wants. Zero removes it."""
    _require_open(member.group)
    host = member.group.host
    if find_line(load_cart(session, host, lock=True), dish_id, member.id):
        set_quantity(session, host, dish_id, quantity, member.id)
    else:
        add_item(session, host, dish_id, quantity, member=member)
    return table(session, member)


def _find_group(session: Session, code: str, lock: bool = False) -> GroupSession:
    query = (
        select(GroupSession)
        .where(GroupSession.code == code)
        .options(joinedload(GroupSession.host).joinedload(User.profile))
    )
    if lock:
        query = query.with_for_update(of=GroupSession)
    group = session.scalar(query)
    if group is None:
        raise DomainError("NOT_FOUND", "This group link does not exist")
    return group


def _load_host_cart(session: Session, group: GroupSession) -> Cart:
    return load_cart(session, group.host)


def _is_open(group: GroupSession) -> bool:
    return group.expires_at > clock.utc_now()


def _require_open(group: GroupSession) -> None:
    if not _is_open(group):
        raise DomainError("GROUP_CLOSED", "This group order is closed")
