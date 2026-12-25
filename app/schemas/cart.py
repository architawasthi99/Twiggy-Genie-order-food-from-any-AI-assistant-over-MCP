
from pydantic import BaseModel, ConfigDict, Field


class CartItemCreate(BaseModel):
    dish_id: int
    quantity: int = Field(default=1, ge=1, le=50)


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1, le=50)


class CartItemResponse(BaseModel):
    id: int
    dish_id: int
    dish_name: str
    price: float
    quantity: int
    item_total: float


class CartResponse(BaseModel):
    id: int | None = None
    user_id: int
    restaurant_id: int | None = None
    restaurant_name: str = ""
    items: list[CartItemResponse] = Field(default_factory=list)
    total_items: int = 0
    subtotal: float = 0.0

    model_config = ConfigDict(from_attributes=True)
