"""
Database engine and session management.

Uses SQLAlchemy's standard sessionmaker pattern with a FastAPI dependency
(`get_db`) that ensures every request gets its own session and that the
session is always closed, even if the request raises an exception.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import settings

# pool_pre_ping avoids "server closed the connection unexpectedly" errors
# from free-tier Postgres providers (Neon/Supabase) that idle-timeout connections.
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    echo=settings.debug and not settings.is_production,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a DB session and guarantees cleanup."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
