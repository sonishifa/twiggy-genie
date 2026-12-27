from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from twiggy.agent.history import recent_context
from twiggy.agent.llm import Message as LLMMessage
from twiggy.agent.prompt import build_instructions
from twiggy.agent.stated_limits import lasting_max_total, stated_allergens
from twiggy.config import get_settings
from twiggy.core.accounts import ProfileData, issue_token, require_complete
from twiggy.core.cart import view
from twiggy.core.errors import DomainError
from twiggy.db import get_engine
from twiggy.models import Conversation, Message, TokenKind, User

LIMIT_WINDOW = timedelta(hours=24)


@dataclass(frozen=True)
class TurnStart:
    context: list[LLMMessage]
    pending_confirmation_id: str | None
    avoid_allergens: list[str]
    max_total: int | None
    agent_token: str
    over_message_limit: bool


def open_conversation(session: Session, user: User, conversation_id: UUID | None) -> UUID:
    require_complete(user)
    if conversation_id is None:
        conversation = Conversation(user_id=user.id)
        session.add(conversation)
        session.flush()
        return conversation.id
    owned = select(Conversation.id).where(
        Conversation.id == conversation_id, Conversation.user_id == user.id
    )
    if session.scalar(owned) is None:
        raise DomainError("NOT_FOUND", "There is no such conversation")
    return conversation_id


def start_turn(conversation_id: UUID, text: str) -> TurnStart:
    """Record the message and take the pending preview, so it can be answered only once."""
    with Session(get_engine()) as session, session.begin():
        conversation = session.get_one(Conversation, conversation_id, with_for_update=True)
        pending = conversation.pending_confirmation_id
        conversation.pending_confirmation_id = None
        conversation.messages.append(
            Message(role="user", content={"role": "user", "content": text})
        )
        session.flush()

        user = session.get_one(User, conversation.user_id, options=[joinedload(User.profile)])
        messages = [message.content for message in conversation.messages]
        said_by_user = [message["content"] for message in messages if message["role"] == "user"]
        profile = ProfileData.model_validate(user.profile)
        cart = view(session, user)
        start = TurnStart(
            context=recent_context(messages),
            pending_confirmation_id=pending,
            avoid_allergens=stated_allergens(said_by_user),
            max_total=lasting_max_total(messages),
            agent_token=issue_token(session, user.id, TokenKind.AGENT),
            over_message_limit=_is_over_limit(session, user),
        )
    # Outside the transaction, because looking up the weather can take a moment.
    start.context.insert(0, {"role": "system", "content": build_instructions(profile, cart)})
    return start


def save_messages(conversation_id: UUID, messages: list[LLMMessage]) -> None:
    with Session(get_engine()) as session, session.begin():
        session.add_all(
            Message(conversation_id=conversation_id, role=message["role"], content=message)
            for message in messages
        )


def set_pending(conversation_id: UUID, confirmation_id: str) -> None:
    with Session(get_engine()) as session, session.begin():
        conversation = session.get_one(Conversation, conversation_id)
        conversation.pending_confirmation_id = confirmation_id


def _is_over_limit(session: Session, user: User) -> bool:
    settings = get_settings()
    by_this_user = func.count().filter(Conversation.user_id == user.id)
    sent = (
        select(by_this_user, func.count())
        .select_from(Message)
        .join(Conversation)
        .where(Message.role == "user", Message.created_at > func.now() - LIMIT_WINDOW)
    )
    from_user, overall = session.execute(sent).one()
    return from_user > settings.chat_messages_per_user or overall > settings.chat_messages_overall
