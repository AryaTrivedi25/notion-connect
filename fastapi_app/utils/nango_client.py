"""
fastapi_app/utils/nango_client.py

Reusable async HTTP client for the Nango API.
Provides:
  - get_connection() — retrieve connection metadata
  - proxy_post()     — route API calls through Nango proxy (token injected by Nango)

All Notion API calls go through proxy_post(). The raw access token is
never retrieved or handled by our application code for provider calls.
"""
from __future__ import annotations

import logging
from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
    before_sleep_log,
)

from shared.config import get_settings

logger = logging.getLogger(__name__)

# Exceptions that warrant a retry (transient network issues)
_RETRYABLE = (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError)


class NangoAuthError(Exception):
    """Raised when Nango returns 401 — bad secret key."""


class NangoConnectionError(Exception):
    """Raised when a connection_id is not found in Nango (404) or another client error."""


class NangoServerError(Exception):
    """Raised on 5xx responses from Nango (retried automatically)."""


class NangoClient:
    """
    Async HTTP client for the Nango REST API.

    Two usage patterns:
      1. get_connection()  — fetch raw connection metadata from Nango
      2. proxy_post()      — make a proxied POST request to the provider (e.g. Notion)
                             Nango injects the access token automatically.

    Usage:
        async with NangoClient() as client:
            result = await client.proxy_post(
                connection_id="some-uuid",
                endpoint="/v1/search",
                json_body={"page_size": 10},
            )
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._base_url = settings.nango_base_url.rstrip("/")
        self._secret_key = settings.nango_secret_key
        self._provider_config_key = settings.nango_provider_config_key
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "NangoClient":
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            headers={
                "Authorization": f"Bearer {self._secret_key}",
                "Content-Type": "application/json",
            },
            timeout=httpx.Timeout(15.0, connect=5.0),
        )
        return self

    async def __aexit__(self, *_: Any) -> None:
        if self._client:
            await self._client.aclose()

    # ── Public API ────────────────────────────────────────────────────────────

    @retry(
        retry=retry_if_exception_type(_RETRYABLE + (NangoServerError,)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )
    async def get_connection(self, connection_id: str) -> dict[str, Any]:
        """
        Fetch connection metadata from Nango.

        GET /connection/{connection_id}

        Returns the raw JSON dict from Nango.
        Note: prefer proxy_post() for actual provider API calls.
        """
        if not self._client:
            raise RuntimeError("NangoClient must be used as an async context manager.")

        params = {"provider_config_key": self._provider_config_key}

        logger.debug("Fetching Nango connection", extra={"connection_id": connection_id})

        response = await self._client.get(
            f"/connection/{connection_id}",
            params=params,
        )

        self._raise_for_status(response, connection_id)

        data: dict[str, Any] = response.json()
        logger.info(
            "Nango connection fetched",
            extra={
                "connection_id": connection_id,
                "provider_config_key": data.get("provider_config_key"),
            },
        )
        return data

    @retry(
        retry=retry_if_exception_type(_RETRYABLE + (NangoServerError,)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )
    async def proxy_post(
        self,
        connection_id: str,
        endpoint: str,
        json_body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Make a proxied POST request to the provider (Notion) via Nango.

        Nango injects the correct access token automatically — our code
        never handles the raw token for provider API calls.

        Proxy URL: POST /proxy/<endpoint>
        Required headers (sent automatically):
            Authorization:       Bearer <NANGO_SECRET_KEY>
            Connection-Id:       <connection_id>
            Provider-Config-Key: <nango_provider_config_key>

        Args:
            connection_id: The Nango connection ID for the user.
            endpoint:      Provider API path, e.g. "/v1/search".
            json_body:     Optional request body.

        Returns:
            Parsed JSON response from the provider.

        Raises:
            NangoAuthError: Nango secret key is invalid.
            NangoConnectionError: connection_id unknown or provider error.
            NangoServerError: Nango returned 5xx (auto-retried).
        """
        if not self._client:
            raise RuntimeError("NangoClient must be used as an async context manager.")

        endpoint = endpoint.lstrip("/")

        logger.debug(
            "Nango proxy request",
            extra={"connection_id": connection_id, "endpoint": endpoint},
        )

        response = await self._client.post(
            f"/proxy/{endpoint}",
            json=json_body or {},
            headers={
                "Authorization": f"Bearer {self._secret_key}",
                "Connection-Id": connection_id,
                "Provider-Config-Key": self._provider_config_key,
            },
        )

        self._raise_for_status(response, connection_id)

        data: dict[str, Any] = response.json()
        logger.info(
            "Nango proxy response received",
            extra={"connection_id": connection_id, "endpoint": endpoint},
        )
        return data

    # ── Private helpers ───────────────────────────────────────────────────────

    @staticmethod
    def _raise_for_status(response: httpx.Response, connection_id: str) -> None:
        if response.status_code == 200:
            return
        if response.status_code == 401:
            raise NangoAuthError(
                "Nango rejected the secret key (401). Check NANGO_SECRET_KEY."
            )
        if response.status_code == 404:
            raise NangoConnectionError(
                f"Connection '{connection_id}' not found in Nango (404)."
            )
        if response.status_code >= 500:
            raise NangoServerError(
                f"Nango server error {response.status_code}: {response.text[:200]}"
            )
        # Other 4xx (e.g. provider rejected the call)
        raise NangoConnectionError(
            f"Nango returned {response.status_code}: {response.text[:200]}"
        )
