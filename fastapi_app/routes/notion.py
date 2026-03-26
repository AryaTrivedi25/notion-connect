"""
fastapi_app/routes/notion.py

Notion data fetching route.

GET /fetch-notion-data?connection_id=<uuid>
  Flow:
    1. Fetch Notion pages via Nango proxy (no token handling)
    2. Upsert pages to Supabase
    3. Return cleaned document list
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Query, status

from fastapi_app.models.schemas import FetchNotionDataResponse, NotionDocument
from fastapi_app.services.notion_service import NotionService
from fastapi_app.services.supabase_service import SupabaseService
from fastapi_app.utils.nango_client import NangoAuthError, NangoConnectionError
from fastapi_app.utils.supabase_client import get_supabase_client
from shared.config import get_settings

router = APIRouter(prefix="/notion", tags=["notion"])
logger = logging.getLogger(__name__)

_notion_service = NotionService()
_supabase_service = SupabaseService()


@router.get(
    "/fetch-notion-data",
    response_model=FetchNotionDataResponse,
    summary="Fetch and store Notion pages",
    description=(
        "Fetches all accessible Notion pages for a given connection via Nango proxy, "
        "upserts them into Supabase, and returns the clean document list. "
        "Access tokens are never handled by this endpoint."
    ),
)
async def fetch_notion_data(
    connection_id: str = Query(
        ...,
        description="Nango connection_id for this user's Notion integration.",
        min_length=1,
    ),
) -> FetchNotionDataResponse:
    settings = get_settings()

    # ── Step 1: Fetch pages from Notion via Nango proxy ───────────────────────
    try:
        documents: list[NotionDocument] = await _notion_service.fetch_pages(connection_id)
    except (NangoAuthError, NangoConnectionError) as exc:
        logger.error(
            "Nango error while fetching Notion pages",
            extra={"connection_id": connection_id, "error": str(exc)},
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not fetch Notion data via Nango. Check your connection.",
        ) from exc
    except Exception as exc:
        logger.error(
            "Unexpected error fetching Notion pages",
            extra={"connection_id": connection_id, "error": str(exc)},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while fetching Notion data.",
        ) from exc

    # ── Step 2: Upsert to Supabase (if configured) ────────────────────────────
    stored_in_db = False
    if settings.supabase_url and settings.supabase_service_role_key:
        try:
            await _supabase_service.upsert_documents(documents, connection_id)
            stored_in_db = True
        except Exception as exc:
            # Non-fatal: log and continue — we still return the fetched data
            logger.error(
                "Supabase upsert failed (non-fatal)",
                extra={"connection_id": connection_id, "error": str(exc)},
            )
    else:
        logger.info(
            "Supabase not configured — skipping persistence",
            extra={"connection_id": connection_id},
        )

    logger.info(
        "fetch-notion-data complete",
        extra={
            "connection_id": connection_id,
            "document_count": len(documents),
            "stored_in_db": stored_in_db,
        },
    )

    return FetchNotionDataResponse(
        connection_id=connection_id,
        documents=documents,
        total=len(documents),
        stored_in_db=stored_in_db,
    )


@router.get(
    "/documents",
    response_model=FetchNotionDataResponse,
    summary="Retrieve stored Notion documents from Supabase",
    description="Returns previously synced Notion documents from Supabase for a given connection_id.",
)
async def get_stored_documents(
    connection_id: str = Query(..., min_length=1),
) -> FetchNotionDataResponse:
    """Retrieve cached documents from Supabase without calling Notion API."""
    settings = get_settings()

    if not settings.supabase_url or not settings.supabase_service_role_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase is not configured on this server.",
        )

    try:
        documents = await _supabase_service.get_documents(connection_id)
    except Exception as exc:
        logger.error(
            "Error reading documents from Supabase",
            extra={"connection_id": connection_id, "error": str(exc)},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve documents from database.",
        ) from exc

    return FetchNotionDataResponse(
        connection_id=connection_id,
        documents=documents,
        total=len(documents),
        stored_in_db=True,
    )
