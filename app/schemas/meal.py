from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.meal import MealStatus
from app.schemas.user import UserPublic


class MealCreate(BaseModel):
    dish_name: str = Field(min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=1000)
    price: float = Field(gt=0)
    quantity_available: int = Field(gt=0, le=200)
    order_window_close: datetime
    pickup_start: datetime
    pickup_end: datetime

    @model_validator(mode="after")
    def validate_time_ordering(self) -> "MealCreate":
        if self.order_window_close >= self.pickup_start:
            raise ValueError("order_window_close must be before pickup_start.")
        if self.pickup_start >= self.pickup_end:
            raise ValueError("pickup_start must be before pickup_end.")
        return self


class MealOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dish_name: str
    description: str | None
    price: float
    quantity_available: int
    quantity_ordered: int
    order_window_close: datetime
    pickup_start: datetime
    pickup_end: datetime
    status: MealStatus
    cook: UserPublic

    @property
    def quantity_remaining(self) -> int:
        return self.quantity_available - self.quantity_ordered
