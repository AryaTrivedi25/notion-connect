"""
tests/test_notion_service.py

Unit tests for NotionService (Nango proxy-based).

All Notion calls go through NangoClient.proxy_post().
Tests mock NangoClient — no real HTTP traffic.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi_app.services.notion_service import NotionService
from fastapi_app.models.schemas import TokenValidationResult
from fastapi_app.utils.nango_client import NangoConnectionError

FAKE_CONN_ID = "conn-test-xyz"


def _mock_nango_client(return_value=None, side_effect=None):
    """Helper: returns a patched NangoClient context manager."""
    mock_client = AsyncMock()
    if side_effect:
        mock_client.proxy_post = AsyncMock(side_effect=side_effect)
    else:
        mock_client.proxy_post = AsyncMock(return_value=return_value)

    return MagicMock(
        __aenter__=AsyncMock(return_value=mock_client),
        __aexit__=AsyncMock(return_value=False),
    )


@pytest.mark.asyncio
async def test_validate_token_valid_with_data():
    """Proxy returns results → valid=True, has_data=True."""
    proxy_response = {"results": [{"type": "page", "id": "page-1"}], "has_more": False}
    mock_cm = _mock_nango_client(return_value=proxy_response)

    with patch("fastapi_app.services.notion_service.NangoClient", return_value=mock_cm):
        service = NotionService()
        result = await service.validate_token(FAKE_CONN_ID)

    assert isinstance(result, TokenValidationResult)
    assert result.valid is True
    assert result.has_data is True
    assert result.error_code is None


@pytest.mark.asyncio
async def test_validate_token_valid_no_data():
    """Proxy returns empty results → valid=True, has_data=False."""
    proxy_response = {"results": [], "has_more": False}
    mock_cm = _mock_nango_client(return_value=proxy_response)

    with patch("fastapi_app.services.notion_service.NangoClient", return_value=mock_cm):
        service = NotionService()
        result = await service.validate_token(FAKE_CONN_ID)

    assert result.valid is True
    assert result.has_data is False


@pytest.mark.asyncio
async def test_validate_token_nango_connection_error():
    """NangoConnectionError (invalid token / unknown connection) → valid=False."""
    mock_cm = _mock_nango_client(side_effect=NangoConnectionError("Connection not found"))

    with patch("fastapi_app.services.notion_service.NangoClient", return_value=mock_cm):
        service = NotionService()
        result = await service.validate_token(FAKE_CONN_ID)

    assert result.valid is False
    assert result.error_code == "invalid_token"


@pytest.mark.asyncio
async def test_validate_token_unexpected_error():
    """Any unexpected exception → valid=False, error_code='unexpected_error'."""
    mock_cm = _mock_nango_client(side_effect=RuntimeError("Something went wrong"))

    with patch("fastapi_app.services.notion_service.NangoClient", return_value=mock_cm):
        service = NotionService()
        result = await service.validate_token(FAKE_CONN_ID)

    assert result.valid is False
    assert result.error_code == "unexpected_error"


@pytest.mark.asyncio
async def test_fetch_pages_returns_documents():
    """fetch_pages() parses Notion results into NotionDocument list."""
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
    mock_cm = _mock_nango_client(return_value=proxy_response)

    with patch("fastapi_app.services.notion_service.NangoClient", return_value=mock_cm):
        service = NotionService()
        docs = await service.fetch_pages(FAKE_CONN_ID)

    assert len(docs) == 1
    assert docs[0].notion_page_id == "page-abc"
    assert docs[0].title == "My Test Page"
    assert docs[0].connection_id == FAKE_CONN_ID


@pytest.mark.asyncio
async def test_fetch_pages_skips_items_without_id():
    """Pages missing 'id' field are skipped gracefully."""
    proxy_response = {
        "results": [
            {"object": "page", "properties": {}},  # no 'id'
            {"id": "page-valid", "object": "page", "properties": {}},
        ],
        "has_more": False,
    }
    mock_cm = _mock_nango_client(return_value=proxy_response)

    with patch("fastapi_app.services.notion_service.NangoClient", return_value=mock_cm):
        service = NotionService()
        docs = await service.fetch_pages(FAKE_CONN_ID)

    assert len(docs) == 1
    assert docs[0].notion_page_id == "page-valid"
    assert docs[0].title == "Untitled"  # no title → fallback
