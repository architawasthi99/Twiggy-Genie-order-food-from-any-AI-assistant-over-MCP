from types import SimpleNamespace

import pytest
from datetime import datetime, timedelta, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.models import User, Restaurant, Dish, Cart, CartItem, Order, OrderConfirmation
from app.api.orders import confirm_order
from fastapi.testclient import TestClient

from app.main import app
from app.api.auth import get_current_user
from app.api.orders import validate_dish_for_user
from fastapi import HTTPException


@pytest.fixture
def client():
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=999999,
        diet="veg",
        allergens=[]
    )

    yield TestClient(app)

    app.dependency_overrides.clear()


def test_direct_order_placement_is_disabled(client):
    response = client.post("/api/orders/")
    assert response.status_code == 400
    assert "Direct order placement is disabled" in response.json()["detail"]


def test_preview_rejects_missing_delivery_address(client):
    response = client.post("/api/orders/preview", json={})
    assert response.status_code == 400


def test_confirm_rejects_missing_confirmation_id(client):
    response = client.post(
        "/api/orders/confirm",
        json={"user_confirmed": True}
    )
    assert response.status_code == 400



def make_dish(veg_type="veg", jain_friendly=False, allergens=None):
    return SimpleNamespace(
        name="Test Dish",
        veg_type=veg_type,
        jain_friendly=jain_friendly,
        allergens=allergens or []
    )


def make_user(diet="veg", allergens=None):
    return SimpleNamespace(
        diet=diet,
        allergens=allergens or []
    )


def test_jain_user_rejects_nonvegetarian_dish():
    with pytest.raises(HTTPException) as exc:
        validate_dish_for_user(
            make_dish(veg_type="nonveg", jain_friendly=True),
            make_user("jain")
        )

    assert exc.value.status_code == 400


def test_jain_user_rejects_non_jain_vegetarian_dish():
    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(veg_type="veg", jain_friendly=False),
            make_user("jain")
        )


def test_eggetarian_user_rejects_nonvegetarian_dish():
    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(veg_type="nonveg"),
            make_user("eggetarian")
        )


def test_eggetarian_user_accepts_egg_dish():
    validate_dish_for_user(
        make_dish(veg_type="egg"),
        make_user("eggetarian")
    )


def test_vegetarian_user_rejects_egg_dish():
    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(veg_type="egg"),
            make_user("veg")
        )


def test_milk_and_dairy_allergen_aliases_match():
    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(allergens=["dairy"]),
            make_user("veg", allergens=["milk"])
        )


def test_invalid_diet_is_rejected():
    with pytest.raises(HTTPException):
        validate_dish_for_user(
            make_dish(),
            make_user("something-else")
        )



@pytest.fixture
def isolated_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False
    )

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    try:
        user = User(
            id=9001,
            email="checkout-test@example.com",
            diet="veg",
            allergens=[]
        )
        restaurant = Restaurant(
            source_id="checkout-test-restaurant",
            name="Test Restaurant",
            city="Test City",
            cuisine="Test",
            is_open=True,
            prep_time_minutes=20
        )

        db.add_all([user, restaurant])
        db.flush()

        dish = Dish(
            source_id="checkout-test-dish",
            restaurant_id=restaurant.id,
            name="Test Veg Dish",
            price=100,
            is_veg=True,
            is_available=True,
            veg_type="veg",
            jain_friendly=True,
            allergens=[]
        )

        db.add(dish)
        db.flush()

        cart = Cart(
            user_id=user.id,
            restaurant_id=restaurant.id
        )

        db.add(cart)
        db.flush()

        cart_item = CartItem(
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=1
        )

        db.add(cart_item)
        db.flush()

        confirmation = OrderConfirmation(
            confirmation_id="test-confirmation-token",
            user_id=user.id,
            cart_id=cart.id,
            cart_snapshot=[{
                "cart_item_id": cart_item.id,
                "dish_id": dish.id,
                "quantity": 1,
                "price": 100.0
            }],
            subtotal=100.0,
            delivery_fee=30.0,
            total_amount=130.0,
            estimated_delivery_minutes=45,
            delivery_address="Test Address",
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=10)
        )

        db.add(confirmation)
        db.commit()

        yield db, user, cart, cart_item, confirmation

    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_expired_confirmation_is_rejected(isolated_db):
    db, user, cart, cart_item, confirmation = isolated_db

    confirmation.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db.commit()

    with pytest.raises(HTTPException) as exc:
        confirm_order(
            payload={
                "confirmation_id": confirmation.confirmation_id,
                "user_confirmed": True
            },
            db=db,
            current_user=user
        )

    assert exc.value.status_code == 400
    assert db.query(Order).count() == 0


def test_used_confirmation_is_rejected(isolated_db):
    db, user, cart, cart_item, confirmation = isolated_db

    confirmation.used_at = datetime.now(timezone.utc)
    db.commit()

    with pytest.raises(HTTPException) as exc:
        confirm_order(
            payload={
                "confirmation_id": confirmation.confirmation_id,
                "user_confirmed": True
            },
            db=db,
            current_user=user
        )

    assert exc.value.status_code == 409
    assert db.query(Order).count() == 0


def test_modified_cart_after_preview_is_rejected(isolated_db):
    db, user, cart, cart_item, confirmation = isolated_db

    cart_item.quantity = 2
    db.commit()

    with pytest.raises(HTTPException) as exc:
        confirm_order(
            payload={
                "confirmation_id": confirmation.confirmation_id,
                "user_confirmed": True
            },
            db=db,
            current_user=user
        )

    assert exc.value.status_code == 409
    assert "cart or item prices changed" in exc.value.detail
    assert db.query(Order).count() == 0



def test_user_cannot_access_another_users_order(isolated_db):
    from app.api.orders import get_user_order

    db, user, cart, cart_item, confirmation = isolated_db

    other_user = User(
        id=9002,
        email="another-user@example.com",
        diet="veg",
        allergens=[]
    )
    db.add(other_user)
    db.flush()

    order = Order(
        user_id=other_user.id,
        restaurant_id=cart.restaurant_id,
        status="PLACED",
        subtotal=100,
        delivery_fee=30,
        total_amount=130,
        delivery_address="Another User Address",
        estimated_delivery_minutes=45
    )
    db.add(order)
    db.commit()

    with pytest.raises(HTTPException) as exc:
        get_user_order(db, order.id, user.id)

    assert exc.value.status_code == 404


def test_user_order_history_excludes_other_users_orders(isolated_db):
    from app.api.orders import get_order_history

    db, user, cart, cart_item, confirmation = isolated_db

    other_user = User(
        id=9003,
        email="history-user@example.com",
        diet="veg",
        allergens=[]
    )
    db.add(other_user)
    db.flush()

    order = Order(
        user_id=other_user.id,
        restaurant_id=cart.restaurant_id,
        status="PLACED",
        subtotal=100,
        delivery_fee=30,
        total_amount=130,
        delivery_address="Private Address",
        estimated_delivery_minutes=45
    )
    db.add(order)
    db.commit()

    result = get_order_history(
        page=1,
        page_size=10,
        db=db,
        current_user=user
    )

    assert result.total == 0
    assert result.orders == []


@pytest.mark.parametrize("suffix", ["", "/track"])
def test_api_blocks_access_to_another_users_order(isolated_db, suffix):
    db, user, cart, cart_item, confirmation = isolated_db

    other_user = User(
        id=9004,
        email="api-owner@example.com",
        diet="veg",
        allergens=[]
    )
    db.add(other_user)
    db.flush()

    order = Order(
        user_id=other_user.id,
        restaurant_id=cart.restaurant_id,
        status="PLACED",
        subtotal=100,
        delivery_fee=30,
        total_amount=130,
        delivery_address="Private Address",
        estimated_delivery_minutes=45
    )
    db.add(order)
    db.commit()

    def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: user

    try:
        response = TestClient(app).get(
            f"/api/orders/{order.id}{suffix}"
        )
        assert response.status_code == 404
        assert response.json()["detail"] == "Order not found."
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize(
    "action",
    ["cancel", "simulate-status"]
)
def test_api_blocks_unauthorized_order_mutations(isolated_db, action):
    db, user, cart, cart_item, confirmation = isolated_db

    other_user = User(
        id=9005,
        email="mutation-owner@example.com",
        diet="veg",
        allergens=[]
    )
    db.add(other_user)
    db.flush()

    order = Order(
        user_id=other_user.id,
        restaurant_id=cart.restaurant_id,
        status="PLACED",
        subtotal=100,
        delivery_fee=30,
        total_amount=130,
        delivery_address="Private Address",
        estimated_delivery_minutes=45
    )
    db.add(order)
    db.commit()

    original_status = order.status

    def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: user

    try:
        response = TestClient(app).post(
            f"/api/orders/{order.id}/{action}"
        )

        assert response.status_code == 404
        assert response.json()["detail"] == "Order not found."

        db.refresh(order)
        assert order.status == original_status
    finally:
        app.dependency_overrides.clear()


def test_confirmation_token_can_only_be_claimed_once(isolated_db):
    from sqlalchemy import update

    db, user, cart, cart_item, confirmation = isolated_db
    now = datetime.now(timezone.utc)

    first_claim = db.execute(
        update(OrderConfirmation)
        .where(
            OrderConfirmation.id == confirmation.id,
            OrderConfirmation.user_id == user.id,
            OrderConfirmation.used_at.is_(None)
        )
        .values(used_at=now)
    )
    db.commit()

    second_claim = db.execute(
        update(OrderConfirmation)
        .where(
            OrderConfirmation.id == confirmation.id,
            OrderConfirmation.user_id == user.id,
            OrderConfirmation.used_at.is_(None)
        )
        .values(used_at=now + timedelta(seconds=1))
    )
    db.commit()

    assert first_claim.rowcount == 1
    assert second_claim.rowcount == 0
    assert db.query(Order).count() == 0
