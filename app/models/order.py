
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    Float,
    String,
    Text
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        index=True
    )

    restaurant_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("restaurants.id"),
        index=True
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="PLACED"
    )

    subtotal: Mapped[float] = mapped_column(Float)

    delivery_fee: Mapped[float] = mapped_column(
        Float,
        default=0.0
    )

    total_amount: Mapped[float] = mapped_column(Float)

    delivery_address: Mapped[str] = mapped_column(Text)

    estimated_delivery_minutes: Mapped[int] = mapped_column(
        Integer,
        default=45
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    order_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("orders.id", ondelete="CASCADE"),
        index=True
    )

    dish_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("dishes.id")
    )

    dish_name: Mapped[str] = mapped_column(String(255))

    price: Mapped[float] = mapped_column(Float)

    quantity: Mapped[int] = mapped_column(Integer)

    item_total: Mapped[float] = mapped_column(Float)
