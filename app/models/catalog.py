from sqlalchemy import (
    Boolean,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    JSON
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Restaurant(Base):
    __tablename__ = "restaurants"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    source_id: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(255),
        index=True
    )

    city: Mapped[str] = mapped_column(
        String(100),
        index=True
    )

    cuisine: Mapped[str] = mapped_column(
        String(150),
        index=True
    )

    rating: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    prep_time_minutes: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    is_open: Mapped[bool] = mapped_column(
        Boolean,
        default=True
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    latitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    longitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    open_hours: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    price_band: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )


class Dish(Base):
    __tablename__ = "dishes"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    source_id: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True
    )

    restaurant_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("restaurants.id"),
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(255),
        index=True
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    price: Mapped[float] = mapped_column(
        Float
    )

    is_veg: Mapped[bool] = mapped_column(
        Boolean,
        default=True
    )

    is_available: Mapped[bool] = mapped_column(
        Boolean,
        default=True
    )

    veg_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    jain_friendly: Mapped[bool] = mapped_column(
        Boolean,
        default=False
    )

    spice_level: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    allergens: Mapped[list] = mapped_column(
        JSON,
        default=list
    )

    prep_minutes: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    rating: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )