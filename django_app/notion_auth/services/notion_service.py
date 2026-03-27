"""
django_app/notion_auth/services/notion_service.py

Synchronous service for calling the Notion API via the Nango proxy.
Mirrors fastapi_app/services/notion_service.py but uses sync NangoClient.

ALL Notion API calls go through the Nango proxy — the raw access token
is never retrieved or handled by this service.
"""
from __future__ import annotations

import logging
from typing import Any

from ..utils.nango_client import NangoClient, NangoConnectionError

logger = logging.getLogger(__name__)

_SEARCH_ENDPOINT = "v1/search"


class NotionService:
    """
    Encapsulates all Notion API communication via the Nango proxy.
    Methods only require connection_id — no access_token is ever passed.
    """

    def validate_token(self, connection_id: str) -> dict[str, Any]:
        """
        Validates that the Nango connection for this connection_id is working
        by making a minimal POST /v1/search call through the proxy.

        Returns a dict: {valid, has_data, error_code, error_detail}
        """
        logger.info(
            "Validating Notion connection via Nango proxy",
            extra={"connection_id": connection_id},
        )

        try:
            data = self._proxy_search(connection_id, page_size=1)
        except NangoConnectionError as exc:
            logger.warning(
                "Notion validation failed — connection not found or token invalid",
                extra={"connection_id": connection_id, "error": str(exc)},
            )
            return {
                "valid": False,
                "has_data": False,
                "error_code": "invalid_token",
                "error_detail": str(exc),
            }
        except Exception as exc:
            logger.error(
                "Unexpected error during Notion validation",
                extra={"connection_id": connection_id, "error": str(exc)},
            )
            return {
                "valid": False,
                "has_data": False,
                "error_code": "unexpected_error",
                "error_detail": str(exc),
            }

        results = data.get("results", [])
        has_data = len(results) > 0

        logger.info(
            "Notion connection valid",
            extra={"connection_id": connection_id, "has_data": has_data},
        )
        return {"valid": True, "has_data": has_data, "error_code": None, "error_detail": None}

    def fetch_pages(
        self,
        connection_id: str,
        query: str = "",
        page_size: int = 50,
    ) -> list[dict[str, Any]]:
        """
        Fetch Notion pages accessible to this connection via the Nango proxy.

        Returns a list of page dicts with keys:
            notion_page_id, title, connection_id, content
        """
        logger.info(
            "Fetching Notion pages via Nango proxy",
            extra={
                "connection_id": connection_id,
                "query": query,
                "page_size": page_size,
            },
        )

        body: dict[str, Any] = {
            "filter": {"value": "page", "property": "object"},
            "page_size": page_size,
        }
        if query:
            body["query"] = query

        data = self._proxy_search(connection_id, body=body)
        results = data.get("results", [])

        documents = []
        for item in results:
            doc = self._parse_page(item, connection_id)
            if doc:
                documents.append(doc)

        logger.info(
            "Notion pages fetched",
            extra={"connection_id": connection_id, "count": len(documents)},
        )
        return documents

    # ── Private helpers ───────────────────────────────────────────────────────

    def _proxy_search(
        self,
        connection_id: str,
        page_size: int = 1,
        body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Make a proxied POST /v1/search call via Nango."""
        payload = body if body is not None else {"page_size": page_size}
        client = NangoClient()
        return client.proxy_post(
            connection_id=connection_id,
            endpoint=_SEARCH_ENDPOINT,
            json_body=payload,
        )

    @staticmethod
    def _parse_page(
        item: dict[str, Any], connection_id: str
    ) -> dict[str, Any] | None:
        """
        Parse a single Notion search result into a document dict.
        Returns None if required fields are missing.
        """
        page_id = item.get("id")
        if not page_id:
            logger.warning(
                "Notion result missing 'id' — skipping",
                extra={"item_keys": list(item.keys())},
            )
            return None

        title = _extract_title(item)

        return {
            "notion_page_id": page_id,
            "title": title or "Untitled",
            "connection_id": connection_id,
            "user_id": None,
            "content": item,  # Full raw page stored as JSONB for future use
        }


def _extract_title(item: dict[str, Any]) -> str | None:
    """Extract the plain-text title from a Notion page object."""
    properties = item.get("properties", {})

    for key in ("title", "Title", "Name", "name"):
        prop = properties.get(key)
        if not prop:
            continue
        title_arr = prop.get("title", [])
        if title_arr:
            return "".join(t.get("plain_text", "") for t in title_arr)

    return None
