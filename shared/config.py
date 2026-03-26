"""
shared/config.py

Centralised environment variable loader using pydantic-settings.
Both django_app and fastapi_app import from here.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── Nango ────────────────────────────────────────────────────────────────
    nango_secret_key: str
    nango_base_url: str = "https://api.nango.dev"
    nango_provider_config_key: str = "notion"

    # ── Django ───────────────────────────────────────────────────────────────
    django_secret_key: str = "8!r&2xk@v1mn5q$p9l6j^w0zt7ys1eo3hf4ub-icxd_an"
    django_debug: bool = True
    django_allowed_hosts: str = "localhost,127.0.0.1"
    django_database_url: str = "sqlite:///./db.sqlite3"

    # ── Inter-service ────────────────────────────────────────────────────────
    django_validate_url: str = "http://localhost:8000/auth/notion/validate-connection"
    django_internal_secret: str = "jnyAT3RPqOduyMXegDO6MzSjxz6Zgs6w5e_22uAjH1w"

    # ── Supabase ───────────────────────────────────────────────────────────────
    supabase_url: str = ""
    supabase_service_role_key: str = ""  # server-side only — NEVER expose to frontend

    # ── Frontend ───────────────────────────────────────────────────────────────
    frontend_url: str = "http://localhost:3000"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Returns a cached singleton Settings instance.

    Usage:
        from shared.config import get_settings
        settings = get_settings()
        print(settings.nango_secret_key)
    """
    return Settings()
