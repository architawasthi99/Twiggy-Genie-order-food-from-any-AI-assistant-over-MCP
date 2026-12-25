from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.catalog import Restaurant, Dish
from app.models.cart import Cart, CartItem
from app.models.order import Order, OrderItem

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

    user_diet = (user.diet or "").strip().lower()
    dish_type = (dish.veg_type or "").strip().lower()

    if user_diet == "veg" and dish_type != "veg":
        raise HTTPException(
            status_code=400,
            detail=f"{dish.name} is not suitable for a vegetarian diet."
        )

    if user_diet == "jain" and not dish.jain_friendly:
        raise HTTPException(
            status_code=400,
            detail=f"{dish.name} is not Jain-friendly."
        )

    if user_diet == "eggetarian" and dish_type == "nonveg":
        raise HTTPException(
            status_code=400,
            detail=f"{dish.name} is not suitable for an eggetarian diet."
        )

    user_allergens = {
        str(a).strip().lower()
        for a in (user.allergens or [])
    }

    dish_allergens = {
        str(a).strip().lower()
        for a in (dish.allergens or [])
    }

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
# 1. Place Order
# --------------------------------------------------

@router.post(
    "/",
    response_model=OrderResponse,
    status_code=201
)
def place_order(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    try:
        cart = db.query(Cart).filter(
            Cart.user_id == current_user.id
        ).first()

        if not cart:
            raise HTTPException(
                status_code=404,
                detail="Your cart is empty."
            )

        cart_items = db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).all()

        if not cart_items:
            raise HTTPException(
                status_code=400,
                detail="Cannot place an order with an empty cart."
            )

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == cart.restaurant_id
        ).first()

        if not restaurant:
            raise HTTPException(
                status_code=404,
                detail="Restaurant not found."
            )

        if not restaurant.is_open:
            raise HTTPException(
                status_code=400,
                detail="This restaurant is currently closed."
            )

        order_items = []
        subtotal = 0.0

        for cart_item in cart_items:

            dish = db.query(Dish).filter(
                Dish.id == cart_item.dish_id
            ).first()

            if not dish or not dish.is_available:
                raise HTTPException(
                    status_code=400,
                    detail="One or more dishes are no longer available."
                )

            validate_dish_for_user(dish, current_user)

            item_total = float(dish.price) * cart_item.quantity
            subtotal += item_total

            order_items.append(
                OrderItem(
                    dish_id=dish.id,
                    dish_name=dish.name,
                    price=dish.price,
                    quantity=cart_item.quantity,
                    item_total=item_total
                )
            )

        delivery_fee = 30.0
        total_amount = subtotal + delivery_fee

        delivery_address = (
            getattr(current_user, "address", None)
            or current_user.city
        )

        if not delivery_address:
            raise HTTPException(
                status_code=400,
                detail="Please update your delivery location before ordering."
            )

        estimated_delivery = (
            (restaurant.prep_time_minutes or 20) + 25
        )

        order = Order(
            user_id=current_user.id,
            restaurant_id=restaurant.id,
            status="PLACED",
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total_amount=total_amount,
            delivery_address=delivery_address,
            estimated_delivery_minutes=estimated_delivery
        )

        db.add(order)
        db.flush()

        for item in order_items:
            item.order_id = order.id
            db.add(item)

        db.flush()

        db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).delete(synchronize_session=False)

        db.delete(cart)

        db.commit()
        db.refresh(order)

        return build_order_response(db, order)

    except Exception:
        db.rollback()
        raise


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
