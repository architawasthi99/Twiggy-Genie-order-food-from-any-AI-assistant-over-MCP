from pydantic import BaseModel, ConfigDict


class DishResponse(BaseModel):
    id: int
    source_id: str
    restaurant_id: int
    name: str
    description: str | None
    price: float
    is_veg: bool
    is_available: bool
    veg_type: str | None
    jain_friendly: bool
    spice_level: int | None
    allergens: list[str] | None
    prep_minutes: int | None
    rating: float | None

    model_config = ConfigDict(from_attributes=True)


class MenuResponse(BaseModel):
    restaurant_id: int
    restaurant_name: str
    total_dishes: int
    dishes: list[DishResponse]