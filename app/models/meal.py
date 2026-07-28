"""Meal model — a cook's post for what they're preparing on a given day."""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import TimestampedBase


class MealStatus(str, enum.Enum):
    ACTIVE = "active"          # accepting orders
    ORDER_CLOSED = "order_closed"  # order window closed, awaiting pickup
    COMPLETED = "completed"    # pickup window has passed
    CANCELLED = "cancelled"    # cook cancelled the meal entirely


class Meal(TimestampedBase):
    __tablename__ = "meals"

    cook_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    society_id: Mapped[int] = mapped_column(ForeignKey("societies.id"), nullable=False)

    dish_name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    price: Mapped[float] = mapped_column(Numeric(8, 2), nullable=False)

    quantity_available: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity_ordered: Mapped[int] = mapped_column(Integer, default=0)

    # When orders stop being accepted for this meal.
    order_window_close: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # The window during which buyers must come collect their order.
    pickup_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    pickup_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    status: Mapped[MealStatus] = mapped_column(Enum(MealStatus), default=MealStatus.ACTIVE)

    cook: Mapped["User"] = relationship(back_populates="meals_cooked", foreign_keys=[cook_id])
    orders: Mapped[list["Order"]] = relationship(back_populates="meal")

    @property
    def quantity_remaining(self) -> int:
        return self.quantity_available - self.quantity_ordered
