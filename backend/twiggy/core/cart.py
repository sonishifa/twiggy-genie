from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from twiggy.core.catalogue import dish_eta, restaurant_view
from twiggy.core.errors import DomainError
from twiggy.core.safety import (
    allergen_conflicts,
    allergen_warnings,
    diet_conflict,
    normalise_allergens,
)
from twiggy.core.views import CartLine, CartView
from twiggy.models import MAX_QUANTITY, Cart, CartItem, Dish, GroupMember, Profile, User


def view(session: Session, user: User) -> CartView:
    return cart_view(load_cart(session, user), user.profile)


def add_item(
    session: Session,
    user: User,
    dish_id: str,
    quantity: int = 1,
    replace_cart: bool = False,
    avoid_allergens: Sequence[str] = (),
    member: GroupMember | None = None,
) -> CartView:
    """Add a dish for the cart's owner, or for a friend in their group."""
    dish = session.get(Dish, dish_id, options=[joinedload(Dish.restaurant)])
    if dish is None:
        raise DomainError("NOT_FOUND", f"There is no dish {dish_id}")
    check_orderable(dish, user.profile, avoid_allergens, member)
    _check_quantity(quantity)

    cart = load_cart(session, user, lock=True)
    if cart.items and cart.restaurant_id != dish.restaurant_id:
        if not replace_cart:
            raise DomainError(
                "CART_RESTAURANT_CONFLICT",
                "The cart has food from another restaurant. "
                "Ask the user before replacing it with replace_cart.",
            )
        cart.items.clear()

    line = find_line(cart, dish_id, member.id if member else None)
    if line:
        _check_quantity(line.quantity + quantity)
        line.quantity += quantity
    else:
        cart.items.append(CartItem(dish=dish, quantity=quantity, member=member))
    cart.restaurant = dish.restaurant
    session.flush()
    return cart_view(cart, user.profile)


def set_quantity(
    session: Session, user: User, dish_id: str, quantity: int, member_id: UUID | None = None
) -> CartView:
    """Change how many of a dish are in the cart. Zero removes it."""
    cart = load_cart(session, user, lock=True)
    line = find_line(cart, dish_id, member_id)
    if line is None:
        raise DomainError("ITEM_NOT_IN_CART", f"Dish {dish_id} is not in the cart")
    if quantity == 0:
        cart.items.remove(line)
        if not cart.items:
            cart.restaurant = None
    else:
        _check_quantity(quantity)
        check_line(line, user.profile)
        line.quantity = quantity
    session.flush()
    return cart_view(cart, user.profile)


def empty_cart(session: Session, user: User) -> None:
    cart = load_cart(session, user, lock=True)
    cart.items.clear()
    cart.restaurant = None
    session.flush()


def load_cart(session: Session, user: User, lock: bool = False) -> Cart:
    """Locking makes simultaneous changes to one cart happen one after another."""
    query = (
        select(Cart)
        .where(Cart.user_id == user.id)
        .options(
            joinedload(Cart.restaurant),
            joinedload(Cart.items).joinedload(CartItem.dish).joinedload(Dish.restaurant),
            joinedload(Cart.items).joinedload(CartItem.member),
        )
    )
    if lock:
        query = query.with_for_update(of=Cart).execution_options(populate_existing=True)
    return session.scalars(query).unique().one()


def cart_view(cart: Cart, profile: Profile) -> CartView:
    total = sum(item.dish.price * item.quantity for item in cart.items)
    return CartView(
        restaurant=restaurant_view(cart.restaurant) if cart.restaurant else None,
        items=[
            CartLine(
                dish_id=item.dish_id,
                name=item.dish.name,
                price=item.dish.price,
                quantity=item.quantity,
                subtotal=item.dish.price * item.quantity,
                member_id=item.member_id,
                member_name=item.member.name if item.member else None,
            )
            for item in cart.items
        ],
        total=total,
        eta_minutes=max((dish_eta(item.dish, profile) for item in cart.items), default=None),
        warnings=_warnings(cart, profile, total),
    )


def check_line(item: CartItem, profile: Profile, avoid_allergens: Sequence[str] = ()) -> None:
    """Check a cart line. Allergies the owner mentions in chat are only about their own food."""
    check_orderable(item.dish, profile, () if item.member else avoid_allergens, item.member)


def check_orderable(
    dish: Dish,
    profile: Profile,
    avoid_allergens: Sequence[str] = (),
    member: GroupMember | None = None,
) -> None:
    """The single gate every dish passes before it is carted, previewed or ordered.

    The city is always the owner's. Diet and allergens are those of whoever will eat it.
    """
    restaurant = dish.restaurant
    eater = member or profile
    dish_name = f"{dish.name} for {member.name}" if member else dish.name
    allergens = [*eater.allergens, *normalise_allergens(avoid_allergens)]
    if restaurant.city != profile.city:
        raise DomainError(
            "WRONG_CITY", f"{restaurant.name} is in {restaurant.city}, not {profile.city}"
        )
    if not restaurant.is_open:
        raise DomainError("RESTAURANT_CLOSED", f"{restaurant.name} is closed")
    if conflicts := allergen_conflicts(dish, allergens):
        raise DomainError("ALLERGEN_CONFLICT", f"{dish_name}: {', '.join(conflicts)}")
    if conflict := diet_conflict(dish, eater.diet):
        raise DomainError("DIET_CONFLICT", f"{dish_name}: {conflict}")


def _check_quantity(quantity: int) -> None:
    if not 1 <= quantity <= MAX_QUANTITY:
        raise DomainError("INVALID_QUANTITY", f"Order between 1 and {MAX_QUANTITY} of each dish")


def find_line(cart: Cart, dish_id: str, member_id: UUID | None = None) -> CartItem | None:
    wanted = (dish_id, member_id)
    return next((item for item in cart.items if (item.dish_id, item.member_id) == wanted), None)


def _warnings(cart: Cart, profile: Profile, total: int) -> list[str]:
    of_friends = [
        allergen for item in cart.items if item.member for allergen in item.member.allergens
    ]
    warnings = allergen_warnings(list(dict.fromkeys([*profile.allergens, *of_friends])))
    if profile.budget and total > profile.budget:
        warnings.append(f"The total of ₹{total:,} is over your usual budget of ₹{profile.budget:,}")
    for item in cart.items:
        try:
            check_line(item, profile)
        except DomainError as error:
            warnings.append(f"Cannot be ordered: {error.message}")
    return warnings
