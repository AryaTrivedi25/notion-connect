"""
fastapi_app/models/schemas.py

Pydantic v2 schemas shared across FastAPI routes and services.
"""
from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field


# ── Nango ─────────────────────────────────────────────────────────────────────

class NangoConnectionData(BaseModel):
    """
    Parsed response from GET /connection/{connection_id} on Nango API.
    Only the fields we care about are extracted; raw is kept for debugging.
    """

    connection_id: str
    provider_config_key: str
    access_token: str = Field(..., exclude=True)  # NEVER serialize in responses
    provider: str = "notion"
    metadata: Optional[dict[str, Any]] = None

    model_config = {"extra": "allow"}  # tolerate future Nango fields


# ── Notion ────────────────────────────────────────────────────────────────────

class TokenValidationResult(BaseModel):
    """Result of validating a Notion access token via POST /v1/search."""

    valid: bool
    has_data: bool = False
    provider: str = "notion"
    error_code: Optional[str] = None
    error_detail: Optional[str] = None


class NotionDocument(BaseModel):
    """
    A single Notion page parsed from the search results.
    Designed to map 1:1 with the notion_documents Supabase table.
    """

    notion_page_id: str
    title: str
    connection_id: str
    user_id: Optional[str] = None
    content: Optional[dict[str, Any]] = None  # Full raw page as JSONB


class FetchNotionDataResponse(BaseModel):
    """Response from GET /fetch-notion-data."""

    connection_id: str
    documents: list[NotionDocument]
    total: int
    stored_in_db: bool = False  # True once Supabase integration is active


# ── OAuth Callback ────────────────────────────────────────────────────────────

class OAuthCallbackResponse(BaseModel):
    """
    Public response returned by GET /oauth/callback.
    Access token is NEVER included here.
    """

    connection_id: str
    provider: str
    valid: bool
    has_data: bool
    message: str
    error_code: Optional[str] = None


# ── Django Validation ─────────────────────────────────────────────────────────

class DjangoValidationResponse(BaseModel):
    """Response from Django's internal /auth/notion/validate-connection endpoint."""

    valid: bool
    user_id: Optional[int] = None
