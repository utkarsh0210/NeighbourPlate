"""
Logging configuration.

Goal: keep the console readable. By default, FastAPI + SQLAlchemy + passlib
between them will print a full SQL statement (twice, if SQL echo and the
root logger both catch it) and a DEBUG line for every password check, for
every single request — which drowns out anything actually useful.

This module does three things:
  1. Sets a compact format for OUR OWN log lines.
  2. Explicitly silences the noisy third-party loggers (SQLAlchemy's engine
     logger, passlib) regardless of what level the root logger is at.
  3. Leaves a `sql_echo` escape hatch (app/database.py) for when you
     actually need to see raw SQL while debugging a specific query.
"""

import logging

from app.config import settings

# One clean line per log record: time, level, logger name, message.
# No SQL, no request bodies — see RequestLoggingMiddleware in app/main.py
# for a one-line-per-request summary instead.
LOG_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"
DATE_FORMAT = "%H:%M:%S"


def configure_logging() -> None:
    level = getattr(logging, settings.log_level.upper(), logging.INFO)

    logging.basicConfig(level=level, format=LOG_FORMAT, datefmt=DATE_FORMAT, force=True)

    # SQLAlchemy's engine logger is separate from sql_echo — even with
    # echo=False, if this logger's level is ever left at INFO/DEBUG some
    # SQLAlchemy internals still chatter. Force it quiet unless someone
    # explicitly asks for sql_echo.
    logging.getLogger("sqlalchemy.engine").setLevel(
        logging.INFO if settings.sql_echo else logging.WARNING
    )
    logging.getLogger("sqlalchemy.pool").setLevel(logging.WARNING)

    # passlib logs a DEBUG line identifying the bcrypt backend on every
    # single password hash/verify call — useful exactly once, not every request.
    logging.getLogger("passlib").setLevel(logging.WARNING)

    # httpx (used by the TestClient / smoke test) logs every request it makes.
    logging.getLogger("httpx").setLevel(logging.WARNING)
