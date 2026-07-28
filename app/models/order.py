"""
Order model.

Lifecycle: PLACED -> RECONFIRMED -> PICKED_UP (happy path)
                   -> CANCELLED   (buyer cancels, timing matters for strikes)
                   -> NO_SHOW     (buyer never showed up at pickup)

See app/services/reliability.py for how these states affect a buyer's
reliability score and ordering restrictions.
"""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import TimestampedBase


class OrderStatus(str, enum.Enum):
    PLACED = "placed"
    RECONFIRMED = "reconfirmed"
    PICKED_UP = "picked_up"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


class Order(TimestampedBase):
    __tablename__ = "orders"

    meal_id: Mapped[int] = mapped_column(ForeignKey("meals.id"), nullable=False)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    quantity: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[OrderStatus] = mapped_column(Enum(OrderStatus), default=OrderStatus.PLACED)

    reconfirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    picked_up_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    meal: Mapped["Meal"] = relationship(back_populates="orders")
    buyer: Mapped["User"] = relationship(back_populates="orders_placed", foreign_keys=[buyer_id])
