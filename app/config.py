"""
Central configuration for NeighbourPlate backend.

All environment-dependent values (database URL, secrets, CORS origins,
business rule thresholds) are defined here and nowhere else. Other modules
import `settings` from this file instead of reading os.environ directly.

Values are loaded from a `.env` file in development, and from real
environment variables in production (e.g. Render/hosting provider env vars).
See .env.example for the full list of expected variables.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- App ---
    app_name: str = "NeighbourPlate"
    environment: str = "development"  # development | staging | production
    debug: bool = True

    # --- Database ---
    database_url: str
    # Off by default. Set SQL_ECHO=true in .env only when actively debugging
    # a specific query — it prints every SQL statement SQLAlchemy runs.
    sql_echo: bool = False

    # --- Logging ---
    # Controls the app's own log verbosity. Independent of sql_echo above.
    log_level: str = "INFO"  # DEBUG | INFO | WARNING | ERROR

    # --- Auth / Security ---
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440  # 24 hours

    # --- CORS ---
    cors_origins: str = "http://localhost:5173"

    # --- Business rules ---
    # How many minutes before pickup a buyer must reconfirm their order.
    order_reconfirm_window_minutes: int = 120
    # No-show/cancellation strikes allowed within the strike window before restriction.
    no_show_strike_limit: int = 3
    no_show_strike_window_days: int = 30
    no_show_restriction_days: int = 14

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """CORS_ORIGINS is stored as a comma-separated string in .env; parse it here."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """
    Cached settings instance. Using a function (rather than a module-level
    singleton) makes it easy to override settings in tests via
    dependency_overrides on `get_settings`.
    """
    return Settings()


# Convenience import for modules that just want `from app.config import settings`
settings = get_settings()
