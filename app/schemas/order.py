
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class OrderItemResponse(BaseModel):
    id: int
    dish_id: int
    dish_name: str
    price: float
    quantity: int
    item_total: float


class OrderResponse(BaseModel):
    id: int
    user_id: int
    restaurant_id: int
    restaurant_name: str
    status: str
    items: list[OrderItemResponse]
    subtotal: float
    delivery_fee: float
    total_amount: float
    delivery_address: str
    estimated_delivery_minutes: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class OrderListResponse(BaseModel):
    total: int
    orders: list[OrderResponse]


class OrderStatusResponse(BaseModel):
    order_id: int
    status: str
    estimated_delivery_minutes: int
    message: str


class CancelOrderResponse(BaseModel):
    order_id: int
    status: str
    message: str
