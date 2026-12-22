
from pydantic import BaseModel, ConfigDict


class RestaurantResponse(BaseModel):
    id: int
    source_id: str
    name: str
    city: str
    cuisine: str
    rating: float | None
    prep_time_minutes: int | None
    is_open: bool
    description: str | None
    latitude: float | None
    longitude: float | None
    open_hours: str | None
    price_band: int | None

    model_config = ConfigDict(from_attributes=True)


class RestaurantListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    restaurants: list[RestaurantResponse]
