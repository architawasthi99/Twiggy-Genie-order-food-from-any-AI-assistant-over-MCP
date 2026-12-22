from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.catalog import Restaurant, Dish
from app.schemas.menu import MenuResponse, DishResponse


router = APIRouter(
    prefix="/api/restaurants",
    tags=["Menus"]
)


@router.get(
    "/{restaurant_id}/menu",
    response_model=MenuResponse
)
def get_restaurant_menu(
    restaurant_id: int,
    available_only: bool = True,
    veg_type: str | None = None,
    jain_friendly: bool | None = None,
    max_price: float | None = Query(default=None, ge=0),
    exclude_allergens: list[str] | None = Query(default=None),
    db: Session = Depends(get_db)
):
    # Check whether restaurant exists
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    # Start dish query
    query = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    )

    # Filter available dishes
    if available_only:
        query = query.filter(
            Dish.is_available.is_(True)
        )

    # Filter by vegetarian category
    if veg_type:
        query = query.filter(
            Dish.veg_type.ilike(veg_type.strip())
        )

    # Filter Jain-friendly dishes
    if jain_friendly is not None:
        query = query.filter(
            Dish.jain_friendly == jain_friendly
        )

    # Filter by maximum price
    if max_price is not None:
        query = query.filter(
            Dish.price <= max_price
        )

    # Exclude dishes containing specified allergens
    if exclude_allergens:
        excluded = {
            allergen.strip().lower()
            for allergen in exclude_allergens
            if allergen.strip()
        }

        if excluded:
            all_dishes = query.all()

            safe_dish_ids = [
                dish.id
                for dish in all_dishes
                if not excluded.intersection(
                    str(allergen).strip().lower()
                    for allergen in (dish.allergens or [])
                )
            ]

            query = query.filter(
                Dish.id.in_(safe_dish_ids)
            )

    # Sort dishes by rating (highest first)
    dishes = query.order_by(
        Dish.rating.desc()
    ).all()

    return MenuResponse(
        restaurant_id=restaurant.id,
        restaurant_name=restaurant.name,
        total_dishes=len(dishes),
        dishes=dishes
    )


@router.get(
    "/dishes/{dish_id}",
    response_model=DishResponse
)
def get_dish(
    dish_id: int,
    db: Session = Depends(get_db)
):
    # Find dish by ID
    dish = db.query(Dish).filter(
        Dish.id == dish_id
    ).first()

    if not dish:
        raise HTTPException(
            status_code=404,
            detail="Dish not found"
        )

    return dish