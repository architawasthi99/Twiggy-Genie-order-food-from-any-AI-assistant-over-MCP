
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.catalog import Restaurant, Dish
from app.models.cart import Cart, CartItem

from app.schemas.cart import (
    CartItemCreate,
    CartItemUpdate,
    CartResponse,
    CartItemResponse
)

from app.api.auth import get_current_user


router = APIRouter(
    prefix="/api/cart",
    tags=["Cart"]
)


# --------------------------------------------------
# HELPER: BUILD CART RESPONSE
# --------------------------------------------------

def build_cart_response(db: Session, cart: Cart):

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == cart.restaurant_id
    ).first()

    cart_items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    items = []
    subtotal = 0.0
    total_items = 0

    for cart_item in cart_items:

        dish = db.query(Dish).filter(
            Dish.id == cart_item.dish_id
        ).first()

        if not dish:
            continue

        item_total = round(
            dish.price * cart_item.quantity,
            2
        )

        subtotal += item_total
        total_items += cart_item.quantity

        items.append(
            CartItemResponse(
                id=cart_item.id,
                dish_id=dish.id,
                dish_name=dish.name,
                price=dish.price,
                quantity=cart_item.quantity,
                item_total=item_total
            )
        )

    return CartResponse(
        id=cart.id,
        user_id=cart.user_id,
        restaurant_id=cart.restaurant_id,
        restaurant_name=(
            restaurant.name if restaurant else "Unknown"
        ),
        items=items,
        total_items=total_items,
        subtotal=round(subtotal, 2)
    )


# --------------------------------------------------
# HELPER: EMPTY CART RESPONSE
# --------------------------------------------------

def build_empty_cart_response(user_id: int):

    return CartResponse(
        id=None,
        user_id=user_id,
        restaurant_id=None,
        restaurant_name="",
        items=[],
        total_items=0,
        subtotal=0.0
    )


# --------------------------------------------------
# HELPER: VALIDATE DIET AND ALLERGENS
# --------------------------------------------------

def validate_dish_for_user(
    dish: Dish,
    current_user: User
):
    diet = str(current_user.diet or "").strip().lower()
    veg_type = str(dish.veg_type or "").strip().lower()

    if diet not in ["veg", "jain", "eggetarian", "nonveg"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid dietary preference in user profile."
        )

    if diet == "veg" and veg_type != "veg":
        raise HTTPException(
            status_code=400,
            detail="This dish does not match your vegetarian preference"
        )

    if diet == "jain" and (
        veg_type != "veg" or not bool(dish.jain_friendly)
    ):
        raise HTTPException(
            status_code=400,
            detail="This dish is not Jain-friendly"
        )

    if diet == "eggetarian" and veg_type not in ["veg", "egg"]:
        raise HTTPException(
            status_code=400,
            detail="Non-vegetarian dishes are not allowed"
        )

    def normalize_allergens(allergens):
        aliases = {
            "milk": {"milk", "dairy"},
            "dairy": {"milk", "dairy"}
        }

        normalized = set()

        for item in allergens or []:
            item = str(item).strip().lower()

            if item:
                normalized.update(aliases.get(item, {item}))

        return normalized

    user_allergens = normalize_allergens(current_user.allergens)
    dish_allergens = normalize_allergens(dish.allergens)

    conflicting_allergens = user_allergens.intersection(dish_allergens)

    if conflicting_allergens:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Dish contains allergens from your profile",
                "conflicting_allergens": sorted(conflicting_allergens)
            }
        )
# --------------------------------------------------
# HELPER: GET USER CART
# --------------------------------------------------

def get_user_cart(
    db: Session,
    user_id: int
):

    return db.query(Cart).filter(
        Cart.user_id == user_id
    ).first()


# --------------------------------------------------
# 1. ADD ITEM TO CART
# --------------------------------------------------

@router.post(
    "/items",
    response_model=CartResponse
)
def add_to_cart(
    payload: CartItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Find dish
    dish = db.query(Dish).filter(
        Dish.id == payload.dish_id
    ).first()

    if not dish:
        raise HTTPException(
            status_code=404,
            detail="Dish not found"
        )

    if not dish.is_available:
        raise HTTPException(
            status_code=400,
            detail="Dish is currently unavailable"
        )

    # Validate quantity
    if payload.quantity < 1 or payload.quantity > 50:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be between 1 and 50"
        )

    # Find restaurant
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == dish.restaurant_id
    ).first()

    if not restaurant or not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="Restaurant is currently closed"
        )

    # Validate dietary preferences and allergens
    validate_dish_for_user(dish, current_user)

    # Find existing user cart
    cart = get_user_cart(
        db,
        current_user.id
    )

    # Reuse an existing empty cart instead of deleting it.
    # Order confirmations may still reference this cart.
    if cart:

        existing_items_count = db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).count()

        if existing_items_count == 0:
            cart.restaurant_id = dish.restaurant_id

    # Prevent mixing restaurants only if cart has items
    if cart and cart.restaurant_id != dish.restaurant_id:

        raise HTTPException(
            status_code=400,
            detail=(
                "Your cart contains items from another restaurant. "
                "Clear it before switching restaurants."
            )
        )

    # Create a new cart if required
    if not cart:

        cart = Cart(
            user_id=current_user.id,
            restaurant_id=dish.restaurant_id
        )

        db.add(cart)
        db.flush()

    # Check whether dish already exists in cart
    cart_item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish.id
    ).first()

    if cart_item:

        new_quantity = (
            cart_item.quantity + payload.quantity
        )

        if new_quantity > 50:
            raise HTTPException(
                status_code=400,
                detail="Maximum quantity of 50 per dish is allowed"
            )

        cart_item.quantity = new_quantity

    else:

        cart_item = CartItem(
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=payload.quantity
        )

        db.add(cart_item)

    db.commit()
    db.refresh(cart)

    return build_cart_response(db, cart)


# --------------------------------------------------
# 2. VIEW CART
# --------------------------------------------------

@router.get(
    "",
    response_model=CartResponse
)
def view_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    cart = get_user_cart(
        db,
        current_user.id
    )

    # Return empty cart instead of 404
    if not cart:
        return build_empty_cart_response(current_user.id)

    # Handle stale empty cart
    item_count = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).count()

    if item_count == 0:

        db.delete(cart)
        db.commit()

        return build_empty_cart_response(current_user.id)

    return build_cart_response(db, cart)


# --------------------------------------------------
# 3. UPDATE CART ITEM QUANTITY
# --------------------------------------------------

@router.put(
    "/items/{item_id}",
    response_model=CartResponse
)
def update_cart_item(
    item_id: int,
    payload: CartItemUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    if payload.quantity < 1 or payload.quantity > 50:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be between 1 and 50"
        )

    cart = get_user_cart(
        db,
        current_user.id
    )

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Cart not found"
        )

    cart_item = db.query(CartItem).filter(
        CartItem.id == item_id,
        CartItem.cart_id == cart.id
    ).first()

    if not cart_item:
        raise HTTPException(
            status_code=404,
            detail="Cart item not found"
        )

    # Update quantity
    cart_item.quantity = payload.quantity

    db.commit()
    db.refresh(cart)

    return build_cart_response(db, cart)


# --------------------------------------------------
# 4. REMOVE ITEM FROM CART
# --------------------------------------------------

@router.delete(
    "/items/{item_id}"
)
def remove_cart_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    cart = get_user_cart(
        db,
        current_user.id
    )

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Cart not found"
        )

    cart_item = db.query(CartItem).filter(
        CartItem.id == item_id,
        CartItem.cart_id == cart.id
    ).first()

    if not cart_item:
        raise HTTPException(
            status_code=404,
            detail="Cart item not found"
        )

    db.delete(cart_item)
    db.flush()

    remaining_items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).count()

    # Keep the cart row because order_confirmations may reference it.
    if remaining_items == 0:
        db.commit()

        return {
            "message": "Item removed. Cart is now empty."
        }

    db.commit()
    db.refresh(cart)

    return build_cart_response(db, cart)


# --------------------------------------------------
# 5. CLEAR ENTIRE CART
# --------------------------------------------------

@router.delete("")
def clear_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    cart = get_user_cart(
        db,
        current_user.id
    )

    if not cart:
        return {
            "message": "Cart is already empty"
        }

    db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).delete(synchronize_session=False)

    # Preserve cart row for existing order confirmations.
    db.commit()

    return {
        "message": "Cart cleared successfully"
    }
