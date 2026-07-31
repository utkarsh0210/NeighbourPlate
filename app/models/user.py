"""
User model.

Every resident is a single User record — there is no separate "cook" vs
"buyer" account type. Anyone can post a meal (acting as a cook) and place
an order (acting as a buyer). See docs/concept.md for the product reasoning.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import TimestampedBase


class Society(TimestampedBase):
    """A housing society / gated community. Orders and meals are scoped to one society."""

    __tablename__ = "societies"

    name: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False)

    users: Mapped[list["User"]] = relationship(back_populates="society")


class User(TimestampedBase):
    __tablename__ = "users"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[str] = mapped_column(String(15), nullable=False, unique=True, index=True)
    email: Mapped[str | None] = mapped_column(String(150), unique=True, index=True, nullable=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)

    house_no: Mapped[str] = mapped_column(String(20), nullable=False)
    society_id: Mapped[int] = mapped_column(ForeignKey("societies.id"), nullable=False)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # --- Trust / reliability (buyer-side no-show tracking) ---
    reliability_score: Mapped[float] = mapped_column(Float, default=100.0)
    is_order_restricted: Mapped[bool] = mapped_column(Boolean, default=False)
    restricted_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Rolling strike counter for the no-show/late-cancellation window. Tracked
    # as explicit counters (rather than re-querying Order history by
    # timestamp on every check) to avoid datetime-comparison edge cases that
    # vary subtly across SQLite/Postgres and OS platforms — see
    # app/services/reliability.py for the full explanation.
    active_strikes: Mapped[int] = mapped_column(Integer, default=0)
    first_active_strike_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    society: Mapped["Society"] = relationship(back_populates="users")
    meals_cooked: Mapped[list["Meal"]] = relationship(back_populates="cook", foreign_keys="Meal.cook_id")
    orders_placed: Mapped[list["Order"]] = relationship(back_populates="buyer", foreign_keys="Order.buyer_id")
