"""
Timezone-safety helper.

Postgres (our production DB) preserves timezone info correctly on
TIMESTAMPTZ columns. SQLite (used for quick local dev/tests) does not,
and returns naive datetimes even for DateTime(timezone=True) columns.
Comparing a naive and aware datetime raises TypeError, so any code that
compares "now" against a DB-sourced datetime should go through this helper.
"""

from datetime import datetime, timezone


def ensure_aware(dt: datetime) -> datetime:
    """If `dt` is naive, assume it's UTC (our storage convention) and attach tzinfo."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt
