
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.database import get_db
from app.models.catalog import Restaurant
from app.schemas.restaurant import (
    RestaurantResponse,
    RestaurantListResponse
)

router = APIRouter(prefix="/api/restaurants", tags=["Restaurants"])


@router.get("/", response_model=RestaurantListResponse)
def search_restaurants(
    search: str | None = None,
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float | None = Query(default=None, ge=0, le=5),
    is_open: bool | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    query = db.query(Restaurant)

    if search:
        search_term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Restaurant.name.ilike(search_term),
                Restaurant.description.ilike(search_term)
            )
        )

    if city:
        query = query.filter(Restaurant.city.ilike(city.strip()))

    if cuisine:
        query = query.filter(Restaurant.cuisine.ilike(f"%{cuisine.strip()}%"))

    if min_rating is not None:
        query = query.filter(Restaurant.rating >= min_rating)

    if is_open is not None:
        query = query.filter(Restaurant.is_open == is_open)

    total = query.count()

    restaurants = (
        query
        .order_by(Restaurant.rating.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return RestaurantListResponse(
        total=total,
        page=page,
        page_size=page_size,
        restaurants=restaurants
    )


@router.get("/{restaurant_id}", response_model=RestaurantResponse)
def get_restaurant(
    restaurant_id: int,
    db: Session = Depends(get_db)
):
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    return restaurant
