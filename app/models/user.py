
from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    full_name: Mapped[str | None] = mapped_column(
        String(120),
        nullable=True
    )

    email: Mapped[str | None] = mapped_column(
        String(255),
        unique=True,
        nullable=True,
        index=True
    )

    password_hash: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    phone_number: Mapped[str | None] = mapped_column(
        String(20),
        unique=True,
        nullable=True,
        index=True
    )

    firebase_uid: Mapped[str | None] = mapped_column(
        String(128),
        unique=True,
        nullable=True,
        index=True
    )

    google_uid: Mapped[str | None] = mapped_column(
        String(128),
        unique=True,
        nullable=True,
        index=True
    )

    city: Mapped[str] = mapped_column(
        String(120),
        default=""
    )

    address: Mapped[str] = mapped_column(
        String(500),
        default=""
    )

    diet: Mapped[str] = mapped_column(
        String(20),
        default="nonveg"
    )

    allergens: Mapped[list] = mapped_column(
        JSON,
        default=list
    )

    default_budget: Mapped[float] = mapped_column(
        Float,
        default=500
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )


