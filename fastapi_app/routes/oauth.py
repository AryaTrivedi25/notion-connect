"""
fastapi_app/routes/oauth.py

OAuth callback route for Notion via Nango.

GET /oauth/callback
  - Validates the connection_id against Django
  - Calls Notion via Nango proxy to verify the connection works
  - Returns a safe, token-free response
  - Access token is NEVER retrieved or handled here
"""
from __future__ import annotations

import logging

import httpx
from fastapi import APIRouter, HTTPException, Query, status

from fastapi_app.models.schemas import (
    DjangoValidationResponse,
    OAuthCallbackResponse,
    TokenValidationResult,
)
from fastapi_app.services.notion_service import NotionService
from fastapi_app.utils.nango_client import NangoAuthError, NangoConnectionError
from shared.config import get_settings

router = APIRouter(prefix="/oauth", tags=["oauth"])
logger = logging.getLogger(__name__)

_notion_service = NotionService()


@router.get(
    "/callback",
    response_model=OAuthCallbackResponse,
    summary="Handle Nango OAuth callback for Notion",
    description=(
        "Called after the user completes the Notion OAuth flow via Nango. "
        "Validates the connection via a proxied Notion API call. "
        "The access token is NEVER retrieved or exposed."
    ),
)
async def oauth_callback(
    connection_id: str = Query(
        ...,
        description="The Nango connection_id returned after the OAuth flow.",
        min_length=1,
    ),
) -> OAuthCallbackResponse:
    settings = get_settings()

    # ── Step 1: Validate connection_id exists in Django ───────────────────────
    django_validation = await _validate_with_django(connection_id, settings)
    if not django_validation.valid:
        logger.warning(
            "Unknown connection_id rejected at callback",
            extra={"connection_id": connection_id},
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"connection_id '{connection_id}' is not registered.",
        )

    logger.info(
        "Connection validated against Django",
        extra={"connection_id": connection_id, "user_id": django_validation.user_id},
    )

    # ── Step 2: Validate via Nango proxy (no token retrieval needed) ──────────
    try:
        validation: TokenValidationResult = await _notion_service.validate_token(connection_id)
    except (NangoAuthError, NangoConnectionError) as exc:
        logger.error(
            "Nango error during callback validation",
            extra={"connection_id": connection_id, "error": str(exc)},
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not validate Notion connection via Nango.",
        ) from exc

    # ── Step 3: Build safe response ───────────────────────────────────────────
    if validation.valid:
        message = (
            "OAuth successful. Notion workspace has accessible data."
            if validation.has_data
            else "OAuth successful. Token is valid but no Notion data found (check integration permissions)."
        )
    else:
        message = validation.error_detail or "Token validation failed."

    return OAuthCallbackResponse(
        connection_id=connection_id,
        provider="notion",
        valid=validation.valid,
        has_data=validation.has_data,
        message=message,
        error_code=validation.error_code,
    )


# ── Internal helpers ──────────────────────────────────────────────────────────

async def _validate_with_django(
    connection_id: str,
    settings,
) -> DjangoValidationResponse:
    """
    Call Django's internal /auth/notion/validate-connection endpoint.
    Uses a shared secret to authenticate the inter-service call.
    """
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(
                settings.django_validate_url,
                json={"connection_id": connection_id},
                headers={"X-Internal-Secret": settings.django_internal_secret},
            )
    except (httpx.TimeoutException, httpx.NetworkError) as exc:
        logger.error(
            "Failed to reach Django validation endpoint",
            extra={"url": settings.django_validate_url, "error": str(exc)},
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cannot reach the Django service. Please try again.",
        ) from exc

    if response.status_code == 403:
        logger.error("Django rejected internal secret — misconfigured DJANGO_INTERNAL_SECRET")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal service configuration error.",
        )

    if response.status_code != 200:
        logger.error(
            "Django validation endpoint unexpected error",
            extra={"status": response.status_code},
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Validation service returned an unexpected error.",
        )

    return DjangoValidationResponse(**response.json())
