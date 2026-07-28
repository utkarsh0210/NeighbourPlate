"""Rating model - two-way feedback tied to a completed order."""

from __future__ import annotations

import enum

from sqlalchemy import Enum, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import TimestampedBase


class RatingDirection(str, enum.Enum):
    BUYER_TO_COOK = "buyer_to_cook"
    COOK_TO_BUYER = "cook_to_buyer"


class Rating(TimestampedBase):
    __tablename__ = "ratings"
    __table_args__ = (
        # Each order can only be rated once per direction (no duplicate spam ratings).
        UniqueConstraint("order_id", "direction", name="uq_rating_order_direction"),
    )

    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False)
    from_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    to_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    direction: Mapped[RatingDirection] = mapped_column(Enum(RatingDirection), nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-5
    comment: Mapped[str | None] = mapped_column(String(500), nullable=True)

    order: Mapped["Order"] = relationship()
