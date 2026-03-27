"""
django_app/notion_auth/services/supabase_service.py

Business logic for reading and writing Notion documents to Supabase.
Mirrors fastapi_app/services/supabase_service.py.

The supabase-python client is already synchronous, so no async changes needed.
"""
from __future__ import annotations

import logging
from typing import Any

from django.conf import settings
from supabase import create_client, Client
from functools import lru_cache

logger = logging.getLogger(__name__)

TABLE = "notion_documents"


@lru_cache(maxsize=1)
def get_supabase_client() -> Client:
    """
    Returns a cached singleton Supabase client (service-role key).

    Raises:
        ValueError: if SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY are not configured.
    """
    supabase_url = getattr(settings, "SUPABASE_URL", "")
    supabase_key = getattr(settings, "SUPABASE_SERVICE_ROLE_KEY", "")

    if not supabase_url:
        raise ValueError("SUPABASE_URL is not configured in settings / .env")
    if not supabase_key:
        raise ValueError("SUPABASE_SERVICE_ROLE_KEY is not configured in settings / .env")

    client: Client = create_client(supabase_url=supabase_url, supabase_key=supabase_key)
    logger.info("Supabase client initialised", extra={"url": supabase_url})
    return client


class SupabaseService:
    """
    Handles all Supabase read/write operations for Notion documents.
    Uses the service-role client (server-side only).
    """

    def upsert_documents(
        self,
        documents: list[dict[str, Any]],
        connection_id: str,
    ) -> int:
        """
        Upsert a list of document dicts into the notion_documents table.

        Uses the (connection_id, notion_page_id) unique constraint to
        update existing rows instead of creating duplicates.

        Returns the number of rows upserted.
        """
        if not documents:
            return 0

        client = get_supabase_client()
        rows = [self._to_row(doc) for doc in documents]

        logger.info(
            "Upserting documents to Supabase",
            extra={"connection_id": connection_id, "count": len(rows)},
        )

        response = (
            client.table(TABLE)
            .upsert(rows, on_conflict="connection_id,notion_page_id")
            .execute()
        )

        upserted = len(response.data) if response.data else 0
        logger.info(
            "Supabase upsert complete",
            extra={"connection_id": connection_id, "upserted": upserted},
        )
        return upserted

    def get_documents(self, connection_id: str) -> list[dict[str, Any]]:
        """
        Retrieve all stored documents for a given connection_id.
        Returns an empty list if no documents are found.
        """
        client = get_supabase_client()

        logger.info(
            "Fetching documents from Supabase",
            extra={"connection_id": connection_id},
        )

        response = (
            client.table(TABLE)
            .select("notion_page_id, title, connection_id, user_id, content")
            .eq("connection_id", connection_id)
            .order("created_at", desc=True)
            .execute()
        )

        rows = response.data or []
        documents = [self._from_row(row) for row in rows]

        logger.info(
            "Fetched documents from Supabase",
            extra={"connection_id": connection_id, "count": len(documents)},
        )
        return documents

    # ── Private helpers ───────────────────────────────────────────────────────

    @staticmethod
    def _to_row(doc: dict[str, Any]) -> dict[str, Any]:
        """Convert a document dict to a Supabase table row dict."""
        return {
            "connection_id": doc["connection_id"],
            "notion_page_id": doc["notion_page_id"],
            "title": doc["title"],
            "user_id": doc.get("user_id"),
            "content": doc.get("content"),
        }

    @staticmethod
    def _from_row(row: dict[str, Any]) -> dict[str, Any]:
        """Convert a Supabase row dict back to a document dict."""
        return {
            "notion_page_id": row["notion_page_id"],
            "title": row.get("title") or "Untitled",
            "connection_id": row["connection_id"],
            "user_id": row.get("user_id"),
            "content": row.get("content"),
        }
