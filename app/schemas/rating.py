from pydantic import BaseModel, Field

from app.models.rating import RatingDirection


class RatingCreate(BaseModel):
    order_id: int
    direction: RatingDirection
    score: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=500)
