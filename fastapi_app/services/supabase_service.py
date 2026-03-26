"""
fastapi_app/services/supabase_service.py

Business logic for reading and writing Notion documents to Supabase.

Extension points:
  - get_documents_with_pagination() — cursor-based pagination for large datasets
  - search_documents(query)         — full-text search via tsvector index
  - delete_documents(connection_id) — cleanup on disconnect
  - add user-level RLS by switching to JWT-authenticated client
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi_app.models.schemas import NotionDocument, FetchNotionDataResponse
from fastapi_app.utils.supabase_client import get_supabase_client

logger = logging.getLogger(__name__)

TABLE = "notion_documents"


class SupabaseService:
    """
    Handles all Supabase read/write operations for Notion documents.
    Uses the service-role client (server-side only).
    """

    async def upsert_documents(
        self,
        documents: list[NotionDocument],
        connection_id: str,
    ) -> int:
        """
        Upsert a list of NotionDocuments into the notion_documents table.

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

    async def get_documents(self, connection_id: str) -> list[NotionDocument]:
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
    def _to_row(doc: NotionDocument) -> dict[str, Any]:
        """Convert a NotionDocument to a Supabase table row dict."""
        return {
            "connection_id": doc.connection_id,
            "notion_page_id": doc.notion_page_id,
            "title": doc.title,
            "user_id": doc.user_id,
            "content": doc.content,
        }

    @staticmethod
    def _from_row(row: dict[str, Any]) -> NotionDocument:
        """Convert a Supabase row dict back to a NotionDocument."""
        return NotionDocument(
            notion_page_id=row["notion_page_id"],
            title=row.get("title") or "Untitled",
            connection_id=row["connection_id"],
            user_id=row.get("user_id"),
            content=row.get("content"),
        )
