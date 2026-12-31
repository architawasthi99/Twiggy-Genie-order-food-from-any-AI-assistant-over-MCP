from datetime import datetime, timedelta, timezone
import secrets

from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.catalog import Restaurant, Dish
from app.models.cart import Cart, CartItem
from app.models.order import Order, OrderItem
from app.models.order_confirmation import OrderConfirmation

from app.schemas.order import (
    OrderResponse,
    OrderItemResponse,
    OrderListResponse,
    OrderStatusResponse,
    CancelOrderResponse
)

from app.api.auth import get_current_user


router = APIRouter(
    prefix="/api/orders",
    tags=["Orders"]
)


# --------------------------------------------------
# Helper: Validate dietary and allergen restrictions
# --------------------------------------------------

def validate_dish_for_user(dish: Dish, user: User):

    user_diet = str(user.diet or "").strip().lower()
    dish_type = str(dish.veg_type or "").strip().lower()

    if user_diet not in ["veg", "jain", "eggetarian", "nonveg"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid dietary preference in user profile."
        )

    if user_diet == "veg" and dish_type != "veg":
        raise HTTPException(
            status_code=400,
            detail=f"{dish.name} is not suitable for a vegetarian diet."
        )

    if user_diet == "jain" and (
        dish_type != "veg" or not bool(dish.jain_friendly)
    ):
        raise HTTPException(
            status_code=400,
            detail=f"{dish.name} is not Jain-friendly."
        )

    if user_diet == "eggetarian" and dish_type not in ["veg", "egg"]:
        raise HTTPException(
            status_code=400,
            detail=f"{dish.name} is not suitable for an eggetarian diet."
        )

    def normalize_allergens(allergens):
        aliases = {
            "milk": {"milk", "dairy"},
            "dairy": {"milk", "dairy"}
        }

        normalized = set()

        for allergen in allergens or []:
            allergen = str(allergen).strip().lower()

            if allergen:
                normalized.update(aliases.get(allergen, {allergen}))

        return normalized

    user_allergens = normalize_allergens(user.allergens)
    dish_allergens = normalize_allergens(dish.allergens)

    if user_allergens.intersection(dish_allergens):
        raise HTTPException(
            status_code=400,
            detail=f"{dish.name} contains an allergen from your profile."
        )


# --------------------------------------------------
# Helper: Build complete order response
# --------------------------------------------------

def build_order_response(db: Session, order: Order):

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == order.restaurant_id
    ).first()

    items = db.query(OrderItem).filter(
        OrderItem.order_id == order.id
    ).all()

    return OrderResponse(
        id=order.id,
        user_id=order.user_id,
        restaurant_id=order.restaurant_id,
        restaurant_name=(
            restaurant.name if restaurant else "Unknown Restaurant"
        ),
        status=order.status,
        items=[
            OrderItemResponse(
                id=item.id,
                dish_id=item.dish_id,
                dish_name=item.dish_name,
                price=item.price,
                quantity=item.quantity,
                item_total=item.item_total
            )
            for item in items
        ],
        subtotal=order.subtotal,
        delivery_fee=order.delivery_fee,
        total_amount=order.total_amount,
        delivery_address=order.delivery_address,
        estimated_delivery_minutes=order.estimated_delivery_minutes,
        created_at=order.created_at
    )


# --------------------------------------------------
# Helper: Find order belonging to current user
# --------------------------------------------------

def get_user_order(db: Session, order_id: int, user_id: int):

    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    return order


# --------------------------------------------------
# Helper: Automatically progress order status
# --------------------------------------------------

def update_order_status_automatically(db: Session, order: Order):
    if order.status in ["CANCELLED", "DELIVERED"]:
        return order

    if not order.created_at:
        return order

    created_at = order.created_at

    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)

    elapsed_minutes = (
        datetime.now(timezone.utc) - created_at
    ).total_seconds() / 60

    if elapsed_minutes >= 18:
        new_status = "DELIVERED"
    elif elapsed_minutes >= 8:
        new_status = "OUT_FOR_DELIVERY"
    elif elapsed_minutes >= 3:
        new_status = "PREPARING"
    elif elapsed_minutes >= 1:
        new_status = "ACCEPTED"
    else:
        new_status = "PLACED"

    if order.status != new_status:
        order.status = new_status
        order.estimated_delivery_minutes = max(
            0, 18 - int(elapsed_minutes)
        )
        db.commit()
        db.refresh(order)

    return order


# --------------------------------------------------
# 1. Secure Order Preview
# --------------------------------------------------

@router.post("/preview")
def preview_order(
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        delivery_address = str(payload.get("delivery_address") or "").strip()

        if not delivery_address:
            raise HTTPException(status_code=400, detail="Please provide a delivery address.")

        if len(delivery_address) > 255:
            raise HTTPException(status_code=400, detail="Delivery address must be 255 characters or fewer.")

        cart = db.query(Cart).filter(Cart.user_id == current_user.id).first()
        if not cart:
            raise HTTPException(status_code=404, detail="Your cart is empty.")

        cart_items = db.query(CartItem).filter(CartItem.cart_id == cart.id).all()
        if not cart_items:
            raise HTTPException(status_code=400, detail="Cannot preview an empty cart.")

        restaurant = db.query(Restaurant).filter(Restaurant.id == cart.restaurant_id).first()
        if not restaurant:
            raise HTTPException(status_code=404, detail="Restaurant not found.")

        if not restaurant.is_open:
            raise HTTPException(status_code=400, detail="This restaurant is currently closed.")

        diet = (current_user.diet or "veg").strip().lower()
        if diet not in {"veg", "jain", "eggetarian", "nonveg"}:
            raise HTTPException(status_code=400, detail="Your dietary preference is invalid. Please update your profile.")

        items = []
        snapshot = []
        subtotal = 0.0
        total_items = 0

        for cart_item in cart_items:
            if cart_item.quantity < 1 or cart_item.quantity > 50:
                raise HTTPException(status_code=400, detail="Each item quantity must be between 1 and 50.")

            dish = db.query(Dish).filter(Dish.id == cart_item.dish_id).first()
            if not dish or not dish.is_available:
                raise HTTPException(status_code=400, detail="One or more dishes are no longer available.")

            if dish.restaurant_id != restaurant.id:
                raise HTTPException(status_code=400, detail="Your cart contains a dish from another restaurant.")

            validate_dish_for_user(dish, current_user)

            price = round(float(dish.price), 2)
            item_total = round(price * cart_item.quantity, 2)
            subtotal = round(subtotal + item_total, 2)
            total_items += cart_item.quantity

            items.append({
                "cart_item_id": cart_item.id,
                "dish_id": dish.id,
                "dish_name": dish.name,
                "quantity": cart_item.quantity,
                "price": price,
                "item_total": item_total
            })

            snapshot.append({
                "cart_item_id": cart_item.id,
                "dish_id": dish.id,
                "quantity": cart_item.quantity,
                "price": price
            })

        delivery_fee = 30.0
        total_amount = round(subtotal + delivery_fee, 2)
        estimated_delivery = (restaurant.prep_time_minutes or 20) + 25
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(minutes=10)
        confirmation_id = secrets.token_urlsafe(32)

        confirmation = OrderConfirmation(
            confirmation_id=confirmation_id,
            user_id=current_user.id,
            cart_id=cart.id,
            cart_snapshot=sorted(snapshot, key=lambda item: item["cart_item_id"]),
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total_amount=total_amount,
            estimated_delivery_minutes=estimated_delivery,
            delivery_address=delivery_address,
            expires_at=expires_at
        )

        db.add(confirmation)
        db.commit()

        return {
            "confirmation_id": confirmation_id,
            "expires_at": expires_at.isoformat(),
            "restaurant": restaurant.name,
            "delivery_address": delivery_address,
            "items": items,
            "total_items": total_items,
            "subtotal": subtotal,
            "delivery_fee": delivery_fee,
            "total_amount": total_amount,
            "estimated_delivery_minutes": estimated_delivery,
            "requires_additional_consent": total_amount > 2000
        }

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# 2. Confirm Order
# --------------------------------------------------

@router.post("/confirm", response_model=OrderResponse, status_code=201)
def confirm_order(
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        confirmation_id = str(payload.get("confirmation_id") or "").strip()
        user_confirmed = payload.get("user_confirmed") is True
        additional_consent = payload.get("additional_consent") is True

        if not confirmation_id:
            raise HTTPException(status_code=400, detail="A valid confirmation ID is required.")

        if not user_confirmed:
            raise HTTPException(status_code=400, detail="Explicit order confirmation is required.")

        confirmation = db.query(OrderConfirmation).filter(
            OrderConfirmation.confirmation_id == confirmation_id,
            OrderConfirmation.user_id == current_user.id
        ).first()

        if not confirmation:
            raise HTTPException(status_code=404, detail="Order preview not found.")

        if confirmation.used_at is not None:
            raise HTTPException(status_code=409, detail="This order confirmation has already been used.")

        now = datetime.now(timezone.utc)
        expires_at = confirmation.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        if expires_at <= now:
            raise HTTPException(status_code=400, detail="Order preview expired. Please preview your order again.")

        if confirmation.total_amount > 2000 and not additional_consent:
            raise HTTPException(status_code=400, detail="Additional consent is required for orders above ?2,000.")

        cart = db.query(Cart).filter(
            Cart.id == confirmation.cart_id,
            Cart.user_id == current_user.id
        ).first()

        if not cart:
            raise HTTPException(status_code=409, detail="Your cart has changed or no longer exists.")

        restaurant = db.query(Restaurant).filter(Restaurant.id == cart.restaurant_id).first()
        if not restaurant or not restaurant.is_open:
            raise HTTPException(status_code=400, detail="The restaurant is unavailable or closed.")

        cart_items = db.query(CartItem).filter(CartItem.cart_id == cart.id).all()
        if not cart_items:
            raise HTTPException(status_code=409, detail="Your cart is empty. Please create a new preview.")

        diet = (current_user.diet or "veg").strip().lower()
        if diet not in {"veg", "jain", "eggetarian", "nonveg"}:
            raise HTTPException(status_code=400, detail="Your dietary preference is invalid. Please update your profile.")

        order_items = []
        current_snapshot = []

        for cart_item in cart_items:
            if cart_item.quantity < 1 or cart_item.quantity > 50:
                raise HTTPException(status_code=400, detail="Each item quantity must be between 1 and 50.")

            dish = db.query(Dish).filter(Dish.id == cart_item.dish_id).first()
            if not dish or not dish.is_available or dish.restaurant_id != restaurant.id:
                raise HTTPException(status_code=400, detail="One or more dishes are unavailable or invalid.")

            validate_dish_for_user(dish, current_user)

            price = round(float(dish.price), 2)
            current_snapshot.append({
                "cart_item_id": cart_item.id,
                "dish_id": dish.id,
                "quantity": cart_item.quantity,
                "price": price
            })

            order_items.append(OrderItem(
                dish_id=dish.id,
                dish_name=dish.name,
                price=price,
                quantity=cart_item.quantity,
                item_total=round(price * cart_item.quantity, 2)
            ))

        saved_snapshot = sorted(
            confirmation.cart_snapshot,
            key=lambda item: item["cart_item_id"]
        )
        current_snapshot = sorted(
            current_snapshot,
            key=lambda item: item["cart_item_id"]
        )

        if current_snapshot != saved_snapshot:
            raise HTTPException(status_code=409, detail="Your cart or item prices changed. Please preview your order again.")

        claim = db.execute(
            update(OrderConfirmation)
            .where(
                OrderConfirmation.id == confirmation.id,
                OrderConfirmation.user_id == current_user.id,
                OrderConfirmation.used_at.is_(None)
            )
            .values(used_at=now)
        )

        if claim.rowcount != 1:
            raise HTTPException(status_code=409, detail="This confirmation has already been used.")

        order = Order(
            user_id=current_user.id,
            restaurant_id=restaurant.id,
            status="PLACED",
            subtotal=confirmation.subtotal,
            delivery_fee=confirmation.delivery_fee,
            total_amount=confirmation.total_amount,
            delivery_address=confirmation.delivery_address,
            estimated_delivery_minutes=confirmation.estimated_delivery_minutes
        )

        db.add(order)
        db.flush()

        for item in order_items:
            item.order_id = order.id
            db.add(item)

        db.query(CartItem).filter(CartItem.cart_id == cart.id).delete(
            synchronize_session=False
        )

        db.commit()
        db.refresh(order)

        return build_order_response(db, order)

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# 3. Block Legacy Direct Order Creation
# --------------------------------------------------

@router.post("/")
def place_order(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    raise HTTPException(
        status_code=400,
        detail="Direct order placement is disabled. Create an order preview and explicitly confirm it."
    )


# --------------------------------------------------
# 2. Get Order History
# --------------------------------------------------

@router.get(
    "/",
    response_model=OrderListResponse
)
def get_order_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    query = db.query(Order).filter(
        Order.user_id == current_user.id
    )

    total = query.count()

    orders = (
        query
        .order_by(Order.created_at.desc(), Order.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    for order in orders:
        update_order_status_automatically(db, order)

    return OrderListResponse(
        total=total,
        orders=[
            build_order_response(db, order)
            for order in orders
        ]
    )


# --------------------------------------------------
# 3. Get Individual Order Details
# --------------------------------------------------

@router.get(
    "/{order_id}",
    response_model=OrderResponse
)
def get_order_details(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    order = get_user_order(
        db, order_id, current_user.id
    )

    update_order_status_automatically(db, order)

    return build_order_response(db, order)


# --------------------------------------------------
# 4. Track Order
# --------------------------------------------------

@router.get(
    "/{order_id}/track",
    response_model=OrderStatusResponse
)
def track_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    order = get_user_order(
        db, order_id, current_user.id
    )

    update_order_status_automatically(db, order)

    messages = {
        "PLACED": "Your order has been placed and is waiting for restaurant acceptance.",
        "ACCEPTED": "The restaurant has accepted your order.",
        "PREPARING": "Your food is being prepared.",
        "OUT_FOR_DELIVERY": "Your order is on its way.",
        "DELIVERED": "Your order has been delivered.",
        "CANCELLED": "Your order has been cancelled."
    }

    return OrderStatusResponse(
        order_id=order.id,
        status=order.status,
        estimated_delivery_minutes=order.estimated_delivery_minutes,
        message=messages.get(
            order.status,
            "Order status is currently unavailable."
        )
    )


# --------------------------------------------------
# 5. Simulate Order Status
# --------------------------------------------------

@router.post(
    "/{order_id}/simulate-status",
    response_model=OrderStatusResponse
)
def simulate_order_status(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    order = get_user_order(
        db, order_id, current_user.id
    )

    status_flow = {
        "PLACED": "ACCEPTED",
        "ACCEPTED": "PREPARING",
        "PREPARING": "OUT_FOR_DELIVERY",
        "OUT_FOR_DELIVERY": "DELIVERED"
    }

    if order.status not in status_flow:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot advance an order with status {order.status}."
        )

    next_status = status_flow[order.status]

    remaining_time = {
        "ACCEPTED": 40,
        "PREPARING": 25,
        "OUT_FOR_DELIVERY": 10,
        "DELIVERED": 0
    }

    order.status = next_status
    order.estimated_delivery_minutes = remaining_time[next_status]

    db.commit()
    db.refresh(order)

    messages = {
        "ACCEPTED": "Restaurant accepted your order.",
        "PREPARING": "Restaurant has started preparing your food.",
        "OUT_FOR_DELIVERY": "Your order is out for delivery.",
        "DELIVERED": "Your order has been delivered successfully."
    }

    return OrderStatusResponse(
        order_id=order.id,
        status=order.status,
        estimated_delivery_minutes=order.estimated_delivery_minutes,
        message=messages[next_status]
    )


# --------------------------------------------------
# 6. Cancel Order
# --------------------------------------------------

@router.post(
    "/{order_id}/cancel",
    response_model=CancelOrderResponse
)
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    order = get_user_order(
        db, order_id, current_user.id
    )

    # Check whether the order is already cancelled.
    if order.status == "CANCELLED":
        raise HTTPException(
            status_code=400,
            detail="Order is already cancelled."
        )

    # Cancellation is allowed only before food preparation.
    if order.status not in ["PLACED", "ACCEPTED"]:
        raise HTTPException(
            status_code=400,
            detail="Order cannot be cancelled after food preparation has started or delivery is completed."
        )

    order.status = "CANCELLED"
    order.estimated_delivery_minutes = 0

    db.commit()
    db.refresh(order)

    return CancelOrderResponse(
        order_id=order.id,
        status=order.status,
        message="Your order has been cancelled successfully."
    )
