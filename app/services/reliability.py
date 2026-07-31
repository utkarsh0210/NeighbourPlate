"""
Reliability scoring and no-show handling.

Implements the strike system discussed in the product design:
- Buyers start at a reliability_score of 100.
- Late cancellations and no-shows reduce the score; advance cancellations
  barely affect it.
- Repeated no-shows/late-cancellations within NO_SHOW_STRIKE_WINDOW_DAYS
  trigger a temporary ordering restriction (NO_SHOW_RESTRICTION_DAYS).

Strikes are tracked as an explicit counter on the User model
(active_strikes / first_active_strike_at) rather than being recomputed by
querying and filtering Order history by timestamp on every check. This is
deliberate: comparing Python datetimes against DB-stored timestamps in a
WHERE clause is subtly fragile across database backends (SQLite stores
timestamps as text with platform/version-dependent formatting; Postgres
handles it differently) and caused a real, hard-to-reproduce bug where the
strike count silently came up short on some platforms. An explicit counter,
updated in application code, sidesteps that whole class of bug and is also
simply cheaper — no re-scanning order history on every order placement.

Kept as a standalone service (not baked into the Order router) so the
scoring rules can evolve independently of the request/response layer,
and so they're easy to unit test in isolation.
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.config import settings
from app.core.time_utils import ensure_aware
from app.models.order import Order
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
        _register_strike(buyer)
    else:
        # Advance cancellations are barely penalized and don't count as a strike —
        # cancelling early is exactly the behavior we want to encourage.
        buyer.reliability_score = _clamp_score(buyer.reliability_score + SCORE_ADVANCE_CANCEL_PENALTY)

    db.add(buyer)


def record_no_show(db: Session, order: Order) -> None:
    """Call when a cook marks a buyer as a no-show at pickup time."""
    buyer = order.buyer
    buyer.reliability_score = _clamp_score(buyer.reliability_score + SCORE_NO_SHOW_PENALTY)
    _register_strike(buyer)
    db.add(buyer)


def _register_strike(buyer: User) -> None:
    """
    Increment the buyer's rolling strike counter and apply a temporary
    restriction if they've hit the limit.

    The window is tracked by `first_active_strike_at`: if the most recent
    strike happened longer ago than the strike window allows, the counter
    resets (treat it as a fresh window) instead of accumulating forever.
    """
    now = datetime.now(timezone.utc)
    window = timedelta(days=settings.no_show_strike_window_days)

    window_has_expired = (
        buyer.first_active_strike_at is not None
        and now - ensure_aware(buyer.first_active_strike_at) > window
    )

    if buyer.active_strikes == 0 or window_has_expired:
        buyer.active_strikes = 1
        buyer.first_active_strike_at = now
    else:
        buyer.active_strikes += 1

    if buyer.active_strikes >= settings.no_show_strike_limit:
        buyer.is_order_restricted = True
        buyer.restricted_until = now + timedelta(days=settings.no_show_restriction_days)


def is_currently_restricted(buyer: User) -> bool:
    """Check + auto-clear an expired restriction."""
    if not buyer.is_order_restricted:
        return False
    if buyer.restricted_until and ensure_aware(buyer.restricted_until) <= datetime.now(timezone.utc):
        # Restriction has expired — caller is responsible for persisting this change.
        buyer.is_order_restricted = False
        buyer.restricted_until = None
        # Also reset the strike counter so they get a genuinely clean slate,
        # not an immediate re-restriction on their very next strike.
        buyer.active_strikes = 0
        buyer.first_active_strike_at = None
        return False
    return True
