from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    Float,
    String,
    JSON
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    confirmation_id: Mapped[str] = mapped_column(
        String(128),
        unique=True,
        index=True
    )

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        index=True
    )

    cart_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("carts.id"),
        index=True
    )

    cart_snapshot: Mapped[list] = mapped_column(
        JSON
    )

    subtotal: Mapped[float] = mapped_column(Float)

    delivery_fee: Mapped[float] = mapped_column(Float)

    total_amount: Mapped[float] = mapped_column(Float)

    estimated_delivery_minutes: Mapped[int] = mapped_column(
        Integer
    )

    delivery_address: Mapped[str] = mapped_column(
        String(255)
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True)
    )

    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )