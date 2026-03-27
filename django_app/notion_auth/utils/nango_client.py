"""
django_app/notion_auth/utils/nango_client.py

Synchronous HTTP client for the Nango API.
Mirrors fastapi_app/utils/nango_client.py but uses requests (sync)
to fit Django's synchronous view model.

Provides:
  - get_connection() — retrieve connection metadata from Nango
  - proxy_post()     — route API calls through Nango proxy (token injected by Nango)

All Notion API calls go through proxy_post(). The raw access token is
never retrieved or handled by our application code for provider calls.
"""
from __future__ import annotations

import logging
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from django.conf import settings

logger = logging.getLogger(__name__)

# ── Exceptions ────────────────────────────────────────────────────────────────

class NangoAuthError(Exception):
    """Raised when Nango returns 401 — bad secret key."""


class NangoConnectionError(Exception):
    """Raised when a connection_id is not found in Nango (404) or another client error."""


class NangoServerError(Exception):
    """Raised on 5xx responses from Nango."""


# ── Retry strategy ────────────────────────────────────────────────────────────

def _build_session() -> requests.Session:
    """Return a requests.Session with automatic retry on transient errors."""
    retry = Retry(
        total=3,
        backoff_factor=1,                    # waits 1s, 2s, 4s between retries
        status_forcelist=[500, 502, 503, 504],
        allowed_methods=["GET", "POST"],
        raise_on_status=False,               # we handle status ourselves
    )
    adapter = HTTPAdapter(max_retries=retry)
    session = requests.Session()
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


# ── Client ────────────────────────────────────────────────────────────────────

class NangoClient:
    """
    Synchronous HTTP client for the Nango REST API.

    Usage:
        client = NangoClient()
        result = client.proxy_post(
            connection_id="some-uuid",
            endpoint="v1/search",
            json_body={"page_size": 10},
        )
    """

    def __init__(self) -> None:
        self._base_url: str = getattr(settings, "NANGO_BASE_URL", "https://api.nango.dev").rstrip("/")
        self._secret_key: str = getattr(settings, "NANGO_SECRET_KEY", "")
        self._provider_config_key: str = getattr(settings, "NANGO_PROVIDER_CONFIG_KEY", "notion")
        self._session: requests.Session = _build_session()
        self._session.headers.update({
            "Authorization": f"Bearer {self._secret_key}",
            "Content-Type": "application/json",
        })

    # ── Public API ────────────────────────────────────────────────────────────

    def get_connection(self, connection_id: str) -> dict[str, Any]:
        """
        Fetch connection metadata from Nango.

        GET /connection/{connection_id}

        Returns the raw JSON dict from Nango.
        Note: prefer proxy_post() for actual provider API calls.
        """
        params = {"provider_config_key": self._provider_config_key}

        logger.debug("Fetching Nango connection", extra={"connection_id": connection_id})

        try:
            response = self._session.get(
                f"{self._base_url}/connection/{connection_id}",
                params=params,
                timeout=15.0,
            )
        except requests.exceptions.ConnectionError as exc:
            raise NangoConnectionError(f"Network error reaching Nango: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            raise NangoConnectionError(f"Timeout reaching Nango: {exc}") from exc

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

    def proxy_post(
        self,
        connection_id: str,
        endpoint: str,
        json_body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Make a proxied POST request to the provider (Notion) via Nango.

        Nango injects the correct access token automatically — our code
        never handles the raw token for provider API calls.

        Args:
            connection_id: The Nango connection ID for the user.
            endpoint:      Provider API path, e.g. "v1/search".
            json_body:     Optional request body.

        Returns:
            Parsed JSON response from the provider.

        Raises:
            NangoAuthError:       Nango secret key is invalid.
            NangoConnectionError: connection_id unknown or provider error.
            NangoServerError:     Nango returned 5xx.
        """
        endpoint = endpoint.lstrip("/")

        logger.debug(
            "Nango proxy request",
            extra={"connection_id": connection_id, "endpoint": endpoint},
        )

        try:
            response = self._session.post(
                f"{self._base_url}/proxy/{endpoint}",
                json=json_body or {},
                headers={
                    "Authorization": f"Bearer {self._secret_key}",
                    "Connection-Id": connection_id,
                    "Provider-Config-Key": self._provider_config_key,
                },
                timeout=15.0,
            )
        except requests.exceptions.ConnectionError as exc:
            raise NangoConnectionError(f"Network error reaching Nango proxy: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            raise NangoConnectionError(f"Timeout reaching Nango proxy: {exc}") from exc

        self._raise_for_status(response, connection_id)

        data: dict[str, Any] = response.json()
        logger.info(
            "Nango proxy response received",
            extra={"connection_id": connection_id, "endpoint": endpoint},
        )
        return data

    # ── Private helpers ───────────────────────────────────────────────────────

    @staticmethod
    def _raise_for_status(response: requests.Response, connection_id: str) -> None:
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
