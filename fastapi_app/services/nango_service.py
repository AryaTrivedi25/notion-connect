"""
fastapi_app/services/nango_service.py

Business logic layer over NangoClient.
Responsible for extracting and validating data from Nango's raw response.

Extension points:
  - persist connection metadata to Supabase/DB here
  - emit events / audit logs on successful token retrieval
"""
from __future__ import annotations

import logging

from fastapi_app.utils.nango_client import NangoClient, NangoAuthError, NangoConnectionError
from fastapi_app.models.schemas import NangoConnectionData

logger = logging.getLogger(__name__)


class NangoService:
    """
    Higher-level service that wraps NangoClient.

    Raises:
        NangoAuthError: Propagated when Nango rejects the secret key.
        NangoConnectionError: Propagated when connection_id is unknown.
        ValueError: Nango response is missing required fields.
    """

    async def get_connection(self, connection_id: str) -> NangoConnectionData:
        """
        Fetch and parse the Nango connection for the given connection_id.

        IMPORTANT: The returned NangoConnectionData.access_token is marked
        exclude=True — it will NOT appear in any JSON serialization.
        Use it only server-side (e.g., pass to NotionService).
        """
        async with NangoClient() as client:
            raw = await client.get_connection(connection_id)

        # ── Extract fields ────────────────────────────────────────────────────
        credentials = raw.get("credentials", {})
        access_token = credentials.get("access_token") or raw.get("access_token")

        if not access_token:
            logger.error(
                "Nango response missing access_token",
                extra={"connection_id": connection_id, "keys": list(raw.keys())},
            )
            raise ValueError(
                f"Nango response for connection '{connection_id}' is missing access_token."
            )

        data = NangoConnectionData(
            connection_id=connection_id,
            provider_config_key=raw.get("provider_config_key", "notion"),
            access_token=access_token,
            provider=raw.get("provider", "notion"),
            metadata=raw.get("metadata"),
        )

        # Log without exposing token
        logger.info(
            "Connection data extracted from Nango",
            extra={
                "connection_id": connection_id,
                "provider_config_key": data.provider_config_key,
                "has_metadata": data.metadata is not None,
            },
        )

        return data
