"""
Reliability scoring and no-show handling.

Implements the strike system discussed in the product design:
- Buyers start at a reliability_score of 100.
- Late cancellations and no-shows reduce the score; advance cancellations
  barely affect it.
- Repeated no-shows within NO_SHOW_STRIKE_WINDOW_DAYS trigger a temporary
  ordering restriction (NO_SHOW_RESTRICTION_DAYS).

Kept as a standalone service (not baked into the Order router) so the
scoring rules can evolve independently of the request/response layer,
and so they're easy to unit test in isolation.
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.config import settings
from app.core.time_utils import ensure_aware
from app.models.order import Order, OrderStatus
from app.models.user import User

# Score deltas — tuned conservatively; adjust based on real-world behavior.
SCORE_NO_SHOW_PENALTY = -15.0
SCORE_LATE_CANCEL_PENALTY = -8.0
SCORE_ADVANCE_CANCEL_PENALTY = -1.0
SCORE_COMPLETED_ORDER_BONUS = 1.0
SCORE_FLOOR = 0.0
SCORE_CEILING = 100.0

# A cancellation within this many minutes of pickup_start counts as "late".
LATE_CANCELLATION_THRESHOLD_MINUTES = 60


def _clamp_score(score: float) -> float:
    return max(SCORE_FLOOR, min(SCORE_CEILING, score))


def record_pickup_completed(db: Session, order: Order) -> None:
    """Call when a cook marks an order as successfully picked up."""
    buyer = order.buyer
    buyer.reliability_score = _clamp_score(buyer.reliability_score + SCORE_COMPLETED_ORDER_BONUS)
    db.add(buyer)


def record_cancellation(db: Session, order: Order, pickup_start: datetime) -> None:
    """Call when a buyer cancels an order. Penalty depends on how close to pickup it is."""
    now = datetime.now(timezone.utc)
    minutes_to_pickup = (ensure_aware(pickup_start) - now).total_seconds() / 60

    buyer = order.buyer
    if minutes_to_pickup <= LATE_CANCELLATION_THRESHOLD_MINUTES:
        buyer.reliability_score = _clamp_score(buyer.reliability_score + SCORE_LATE_CANCEL_PENALTY)
    else:
        buyer.reliability_score = _clamp_score(buyer.reliability_score + SCORE_ADVANCE_CANCEL_PENALTY)

    db.add(buyer)
    _apply_strike_check(db, buyer)


def record_no_show(db: Session, order: Order) -> None:
    """Call when a cook marks a buyer as a no-show at pickup time."""
    buyer = order.buyer
    buyer.reliability_score = _clamp_score(buyer.reliability_score + SCORE_NO_SHOW_PENALTY)
    db.add(buyer)
    _apply_strike_check(db, buyer)


def _apply_strike_check(db: Session, buyer: User) -> None:
    """
    Count no-shows and late cancellations within the strike window.
    If the buyer has hit the strike limit, apply a temporary restriction.
    """
    window_start = datetime.now(timezone.utc) - timedelta(days=settings.no_show_strike_window_days)

    strike_count = (
        db.query(Order)
        .filter(
            Order.buyer_id == buyer.id,
            Order.status.in_([OrderStatus.NO_SHOW, OrderStatus.CANCELLED]),
            Order.updated_at >= window_start,
        )
        .count()
    )

    if strike_count >= settings.no_show_strike_limit:
        buyer.is_order_restricted = True
        buyer.restricted_until = datetime.now(timezone.utc) + timedelta(
            days=settings.no_show_restriction_days
        )
        db.add(buyer)


def is_currently_restricted(buyer: User) -> bool:
    """Check + auto-clear an expired restriction."""
    if not buyer.is_order_restricted:
        return False
    if buyer.restricted_until and ensure_aware(buyer.restricted_until) <= datetime.now(timezone.utc):
        # Restriction has expired — caller is responsible for persisting this change.
        buyer.is_order_restricted = False
        buyer.restricted_until = None
        return False
    return True
