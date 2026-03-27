"""
tests/test_notion_service.py

Unit tests for Django's sync NotionService.
Mocks NangoClient.proxy_post — no real HTTP traffic.
"""
import pytest
from unittest.mock import MagicMock, patch

from django_app.notion_auth.services.notion_service import NotionService
from django_app.notion_auth.utils.nango_client import NangoConnectionError

FAKE_CONN_ID = "conn-test-xyz"


def _patch_nango(return_value=None, side_effect=None):
    """
    Returns a context-manager patch for NangoClient.proxy_post.
    The sync NangoClient is instantiated directly (no context manager), so we
    patch the class and configure the instance's proxy_post method.
    """
    mock_instance = MagicMock()
    if side_effect:
        mock_instance.proxy_post = MagicMock(side_effect=side_effect)
    else:
        mock_instance.proxy_post = MagicMock(return_value=return_value)

    return patch(
        "django_app.notion_auth.services.notion_service.NangoClient",
        return_value=mock_instance,
    )


# ── validate_token ────────────────────────────────────────────────────────────

def test_validate_token_valid_with_data():
    """Proxy returns results → valid=True, has_data=True."""
    proxy_response = {"results": [{"type": "page", "id": "page-1"}], "has_more": False}

    with _patch_nango(return_value=proxy_response):
        service = NotionService()
        result = service.validate_token(FAKE_CONN_ID)

    assert result["valid"] is True
    assert result["has_data"] is True
    assert result["error_code"] is None


def test_validate_token_valid_no_data():
    """Proxy returns empty results → valid=True, has_data=False."""
    proxy_response = {"results": [], "has_more": False}

    with _patch_nango(return_value=proxy_response):
        service = NotionService()
        result = service.validate_token(FAKE_CONN_ID)

    assert result["valid"] is True
    assert result["has_data"] is False


def test_validate_token_nango_connection_error():
    """NangoConnectionError (invalid token / unknown connection) → valid=False."""
    with _patch_nango(side_effect=NangoConnectionError("Connection not found")):
        service = NotionService()
        result = service.validate_token(FAKE_CONN_ID)

    assert result["valid"] is False
    assert result["error_code"] == "invalid_token"
    assert "Connection not found" in result["error_detail"]


def test_validate_token_unexpected_error():
    """Any unexpected exception → valid=False, error_code='unexpected_error'."""
    with _patch_nango(side_effect=RuntimeError("Something went wrong")):
        service = NotionService()
        result = service.validate_token(FAKE_CONN_ID)

    assert result["valid"] is False
    assert result["error_code"] == "unexpected_error"


# ── fetch_pages ───────────────────────────────────────────────────────────────

def test_fetch_pages_returns_documents():
    """fetch_pages() parses Notion results into a list of dicts."""
    proxy_response = {
        "results": [
            {
                "id": "page-abc",
                "object": "page",
                "properties": {
                    "title": {
                        "title": [{"plain_text": "My Test Page"}]
                    }
                },
            }
        ],
        "has_more": False,
    }

    with _patch_nango(return_value=proxy_response):
        service = NotionService()
        docs = service.fetch_pages(FAKE_CONN_ID)

    assert len(docs) == 1
    assert docs[0]["notion_page_id"] == "page-abc"
    assert docs[0]["title"] == "My Test Page"
    assert docs[0]["connection_id"] == FAKE_CONN_ID


def test_fetch_pages_skips_items_without_id():
    """Pages missing 'id' field are skipped gracefully."""
    proxy_response = {
        "results": [
            {"object": "page", "properties": {}},          # no 'id' — should be skipped
            {"id": "page-valid", "object": "page", "properties": {}},
        ],
        "has_more": False,
    }

    with _patch_nango(return_value=proxy_response):
        service = NotionService()
        docs = service.fetch_pages(FAKE_CONN_ID)

    assert len(docs) == 1
    assert docs[0]["notion_page_id"] == "page-valid"
    assert docs[0]["title"] == "Untitled"  # no title → fallback


def test_fetch_pages_with_query():
    """query string is forwarded in the request body."""
    proxy_response = {"results": [], "has_more": False}

    with _patch_nango(return_value=proxy_response) as mock_cls:
        service = NotionService()
        docs = service.fetch_pages(FAKE_CONN_ID, query="meeting notes")

    # proxy_post is always called with keyword args; extract json_body from kwargs
    call_args = mock_cls.return_value.proxy_post.call_args
    body = call_args.kwargs.get("json_body", {})
    assert body.get("query") == "meeting notes"
    assert docs == []
