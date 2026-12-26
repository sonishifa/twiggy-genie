from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    ARRAY,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

MAX_QUANTITY = 50


class Diet(StrEnum):
    VEG = "veg"
    JAIN = "jain"
    EGGETARIAN = "eggetarian"
    NONVEG = "nonveg"


class TokenKind(StrEnum):
    SESSION = "session"
    MCP = "mcp"
    STREAM = "stream"
    EVAL = "eval"
    AGENT = "agent"


class OrderStatus(StrEnum):
    PLACED = "PLACED"
    ACCEPTED = "ACCEPTED"
    PREPARING = "PREPARING"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


class Base(DeclarativeBase):
    type_annotation_map = {  # noqa: RUF012
        str: Text,
        datetime: DateTime(timezone=True),
        list[str]: ARRAY(Text),
        dict[str, Any]: JSONB,
    }


def owned_by(target: str, **options: Any) -> Any:
    return mapped_column(ForeignKey(target, ondelete="CASCADE"), **options)


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    email: Mapped[str | None] = mapped_column(unique=True)
    password_hash: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    profile: Mapped["Profile"] = relationship(back_populates="user")


class Profile(Base):
    __tablename__ = "profiles"

    user_id: Mapped[UUID] = owned_by("users.id", primary_key=True)
    name: Mapped[str]
    # Empty between signing up and the first order. Code past `require_complete` can rely on them.
    address: Mapped[str] = mapped_column(nullable=True)
    city: Mapped[str] = mapped_column(nullable=True)
    lat: Mapped[float] = mapped_column(nullable=True)
    lng: Mapped[float] = mapped_column(nullable=True)
    diet: Mapped[str] = mapped_column(nullable=True)
    allergens: Mapped[list[str]]
    budget: Mapped[int | None]

    user: Mapped[User] = relationship(back_populates="profile")


class SavedAddress(Base):
    __tablename__ = "saved_addresses"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = owned_by("users.id", index=True)
    label: Mapped[str]
    address: Mapped[str]
    city: Mapped[str]
    lat: Mapped[float]
    lng: Mapped[float]
    created_at: Mapped[datetime] = mapped_column(server_default=func.clock_timestamp())


class Token(Base):
    __tablename__ = "tokens"

    token_hash: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[UUID] = owned_by("users.id", index=True)
    kind: Mapped[str]
    expires_at: Mapped[datetime]


class Restaurant(Base):
    __tablename__ = "restaurants"
    __table_args__ = (Index("ix_restaurants_city_is_open", "city", "is_open"),)

    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    city: Mapped[str]
    cuisine: Mapped[str]
    description: Mapped[str]
    lat: Mapped[float]
    lng: Mapped[float]
    rating: Mapped[float]
    open_hours: Mapped[str]
    is_open: Mapped[bool]
    price_band: Mapped[int]

    dishes: Mapped[list["Dish"]] = relationship(back_populates="restaurant", order_by="Dish.id")


class Dish(Base):
    __tablename__ = "dishes"

    id: Mapped[str] = mapped_column(primary_key=True)
    restaurant_id: Mapped[str] = owned_by("restaurants.id", index=True)
    name: Mapped[str]
    veg_type: Mapped[str]
    jain_friendly: Mapped[bool]
    spice_level: Mapped[int]
    allergens: Mapped[list[str]]
    price: Mapped[int]
    prep_minutes: Mapped[int]
    rating: Mapped[float]

    restaurant: Mapped[Restaurant] = relationship(back_populates="dishes")


class Cart(Base):
    """Each user has one cart, which placing an order empties."""

    __tablename__ = "carts"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = owned_by("users.id", unique=True)
    restaurant_id: Mapped[str | None] = owned_by("restaurants.id")

    user: Mapped[User] = relationship()
    restaurant: Mapped[Restaurant | None] = relationship()
    items: Mapped[list["CartItem"]] = relationship(
        back_populates="cart", cascade="all, delete-orphan", order_by="CartItem.id"
    )


class CartItem(Base):
    """A null member means the item is for the cart's owner."""

    __tablename__ = "cart_items"
    __table_args__ = (
        CheckConstraint(f"quantity BETWEEN 1 AND {MAX_QUANTITY}", name="quantity_in_range"),
        UniqueConstraint(
            "cart_id",
            "dish_id",
            "member_id",
            name="one_line_per_dish_and_person",
            postgresql_nulls_not_distinct=True,
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    cart_id: Mapped[UUID] = owned_by("carts.id")
    dish_id: Mapped[str] = owned_by("dishes.id")
    member_id: Mapped[UUID | None] = owned_by("group_members.id")
    quantity: Mapped[int]

    cart: Mapped[Cart] = relationship(back_populates="items")
    dish: Mapped[Dish] = relationship()
    member: Mapped["GroupMember | None"] = relationship()


class Confirmation(Base):
    __tablename__ = "confirmations"

    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[UUID] = owned_by("users.id", index=True)
    cart_fingerprint: Mapped[str]
    total: Mapped[int]
    is_second: Mapped[bool]
    expires_at: Mapped[datetime]
    used_at: Mapped[datetime | None]


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        Index("ix_orders_user_id_placed_at", "user_id", "placed_at"),
        Index(
            "ix_orders_active",
            "placed_at",
            postgresql_where="status NOT IN ('DELIVERED', 'CANCELLED')",
        ),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[UUID] = owned_by("users.id")
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"))
    status: Mapped[str]
    total: Mapped[int]
    address: Mapped[str]
    # Missing on orders placed before live maps.
    lat: Mapped[float | None]
    lng: Mapped[float | None]
    # The road from the restaurant, kept so the routing service is asked once.
    route: Mapped[list[list[float]] | None] = mapped_column(JSONB(none_as_null=True))
    eta_minutes: Mapped[int]
    placed_at: Mapped[datetime]

    restaurant: Mapped[Restaurant] = relationship()
    items: Mapped[list["OrderItem"]] = relationship(order_by="OrderItem.id")
    events: Mapped[list["OrderEvent"]] = relationship(order_by="OrderEvent.id")


class OrderItem(Base):
    """Name and price are copied so later menu changes don't rewrite history."""

    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[str] = owned_by("orders.id", index=True)
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id"))
    name: Mapped[str]
    price: Mapped[int]
    quantity: Mapped[int]
    member_name: Mapped[str | None]


class OrderEvent(Base):
    __tablename__ = "order_events"
    __table_args__ = (UniqueConstraint("order_id", "status"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[str] = owned_by("orders.id")
    status: Mapped[str]
    occurred_at: Mapped[datetime]


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = owned_by("users.id", index=True)
    # The preview the user was last asked about. Only a yes in the next message uses it.
    pending_confirmation_id: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    messages: Mapped[list["Message"]] = relationship(order_by="Message.id")


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[UUID] = owned_by("conversations.id", index=True)
    role: Mapped[str]
    content: Mapped[dict[str, Any]]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)


class GroupSession(Base):
    __tablename__ = "group_sessions"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    host_id: Mapped[UUID] = owned_by("users.id", index=True)
    code: Mapped[str] = mapped_column(unique=True)
    expires_at: Mapped[datetime]

    host: Mapped[User] = relationship()


class GroupMember(Base):
    __tablename__ = "group_members"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    group_id: Mapped[UUID] = owned_by("group_sessions.id", index=True)
    name: Mapped[str]
    diet: Mapped[str]
    allergens: Mapped[list[str]]
    token_hash: Mapped[str] = mapped_column(unique=True)

    group: Mapped[GroupSession] = relationship()
