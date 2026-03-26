"""
fastapi_app/utils/supabase_client.py

Singleton Supabase async client (service-role key).

SECURITY:
  - Uses the service-role key which bypasses Row Level Security.
  - This module must ONLY be imported server-side.
  - The key must NEVER be sent to the frontend.

Extension points:
  - Switch to anon key + JWT for user-level RLS in production.
"""
from __future__ import annotations

import logging
from functools import lru_cache

from supabase import create_client, Client

from shared.config import get_settings

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_supabase_client() -> Client:
    """
    Returns a cached singleton Supabase client.

    Call once at startup; safe to reuse across requests.

    Raises:
        ValueError: if SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY are not set.
    """
    settings = get_settings()

    if not settings.supabase_url:
        raise ValueError("SUPABASE_URL is not configured in .env")
    if not settings.supabase_service_role_key:
        raise ValueError("SUPABASE_SERVICE_ROLE_KEY is not configured in .env")

    client: Client = create_client(
        supabase_url=settings.supabase_url,
        supabase_key=settings.supabase_service_role_key,
    )

    logger.info("Supabase client initialised", extra={"url": settings.supabase_url})
    return client
