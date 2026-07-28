from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.order import OrderStatus
from app.schemas.user import UserPublic


class OrderCreate(BaseModel):
    meal_id: int
    quantity: int = Field(default=1, gt=0, le=10)


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    meal_id: int
    quantity: int
    status: OrderStatus
    buyer: UserPublic
    reconfirmed_at: datetime | None
    picked_up_at: datetime | None
    cancelled_at: datetime | None
    created_at: datetime
