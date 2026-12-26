from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, StringConstraints

from twiggy.api.deps import CurrentUser, RawToken, SessionDep
from twiggy.core import groups
from twiggy.core.accounts import Allergens
from twiggy.core.errors import DomainError
from twiggy.core.views import GroupInvite, GroupSummary, GroupTable, Menu
from twiggy.models import Diet, GroupMember

router = APIRouter(prefix="/api/groups", tags=["groups"])


class NewMember(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
    diet: Diet
    allergens: Allergens = []


class MemberToken(BaseModel):
    token: str


class MemberQuantity(BaseModel):
    quantity: int


def get_member(code: str, raw_token: RawToken, session: SessionDep) -> GroupMember:
    member = groups.member_for(session, code, raw_token)
    if member is None:
        raise DomainError("NOT_A_MEMBER", "Join this group first")
    return member


CurrentMember = Annotated[GroupMember, Depends(get_member, scope="function")]


@router.post("", status_code=201)
def start_group(host: CurrentUser, session: SessionDep) -> GroupInvite:
    return groups.open_group(session, host)


@router.get("/mine")
def read_my_group(host: CurrentUser, session: SessionDep) -> GroupInvite | None:
    return groups.current_invite(session, host)


@router.delete("/mine", status_code=204)
def stop_my_group(host: CurrentUser, session: SessionDep) -> None:
    groups.close_groups(session, host)


@router.get("/{code}")
def read_group(code: str, session: SessionDep) -> GroupSummary:
    return groups.summary(session, code)


@router.post("/{code}/members", status_code=201)
def join_group(code: str, body: NewMember, session: SessionDep) -> MemberToken:
    return MemberToken(token=groups.join(session, code, body.name, body.diet, body.allergens))


@router.get("/{code}/table")
def read_table(member: CurrentMember, session: SessionDep) -> GroupTable:
    return groups.table(session, member)


@router.get("/{code}/menu")
def read_member_menu(member: CurrentMember, session: SessionDep) -> Menu:
    return groups.member_menu(session, member)


@router.put("/{code}/items/{dish_id}")
def change_member_dish(
    dish_id: str, body: MemberQuantity, member: CurrentMember, session: SessionDep
) -> GroupTable:
    return groups.set_member_quantity(session, member, dish_id, body.quantity)
