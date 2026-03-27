"""
tests/test_supabase_service.py

Unit tests for Django's SupabaseService.
Mocks get_supabase_client — no real Supabase traffic.
"""
import pytest
from unittest.mock import MagicMock, patch

from django_app.notion_auth.services.supabase_service import SupabaseService

FAKE_CONN_ID = "conn-supabase-xyz"

SAMPLE_DOC = {
    "notion_page_id": "page-001",
    "title": "Test Page",
    "connection_id": FAKE_CONN_ID,
    "user_id": None,
    "content": {"object": "page"},
}


def _mock_supabase_client():
    """Returns a fully mocked Supabase client with chainable query builder."""
    mock_client = MagicMock()

    # Build a chainable query mock: .table().upsert().execute()
    mock_table = MagicMock()
    mock_client.table.return_value = mock_table
    mock_table.upsert.return_value = mock_table
    mock_table.select.return_value = mock_table
    mock_table.eq.return_value = mock_table
    mock_table.order.return_value = mock_table

    return mock_client, mock_table


# ── upsert_documents ──────────────────────────────────────────────────────────

def test_upsert_documents_returns_count():
    """upsert_documents returns the number of rows upserted."""
    mock_client, mock_table = _mock_supabase_client()
    mock_table.execute.return_value = MagicMock(data=[SAMPLE_DOC])

    with patch(
        "django_app.notion_auth.services.supabase_service.get_supabase_client",
        return_value=mock_client,
    ):
        service = SupabaseService()
        count = service.upsert_documents([SAMPLE_DOC], FAKE_CONN_ID)

    assert count == 1
    mock_client.table.assert_called_once_with("notion_documents")
    mock_table.upsert.assert_called_once()


def test_upsert_documents_empty_list_returns_zero():
    """Passing an empty list short-circuits immediately — no Supabase call."""
    mock_client, _ = _mock_supabase_client()

    with patch(
        "django_app.notion_auth.services.supabase_service.get_supabase_client",
        return_value=mock_client,
    ):
        service = SupabaseService()
        count = service.upsert_documents([], FAKE_CONN_ID)

    assert count == 0
    mock_client.table.assert_not_called()


def test_upsert_documents_multiple():
    """Multiple documents are upserted in a single call."""
    docs = [SAMPLE_DOC, {**SAMPLE_DOC, "notion_page_id": "page-002", "title": "Page 2"}]
    mock_client, mock_table = _mock_supabase_client()
    mock_table.execute.return_value = MagicMock(data=docs)

    with patch(
        "django_app.notion_auth.services.supabase_service.get_supabase_client",
        return_value=mock_client,
    ):
        service = SupabaseService()
        count = service.upsert_documents(docs, FAKE_CONN_ID)

    assert count == 2


# ── get_documents ─────────────────────────────────────────────────────────────

def test_get_documents_returns_list():
    """get_documents fetches and returns stored document dicts."""
    db_row = {
        "notion_page_id": "page-001",
        "title": "Test Page",
        "connection_id": FAKE_CONN_ID,
        "user_id": None,
        "content": {"object": "page"},
    }
    mock_client, mock_table = _mock_supabase_client()
    mock_table.execute.return_value = MagicMock(data=[db_row])

    with patch(
        "django_app.notion_auth.services.supabase_service.get_supabase_client",
        return_value=mock_client,
    ):
        service = SupabaseService()
        docs = service.get_documents(FAKE_CONN_ID)

    assert len(docs) == 1
    assert docs[0]["notion_page_id"] == "page-001"
    assert docs[0]["title"] == "Test Page"
    assert docs[0]["connection_id"] == FAKE_CONN_ID


def test_get_documents_empty_result():
    """get_documents returns empty list when no rows found."""
    mock_client, mock_table = _mock_supabase_client()
    mock_table.execute.return_value = MagicMock(data=[])

    with patch(
        "django_app.notion_auth.services.supabase_service.get_supabase_client",
        return_value=mock_client,
    ):
        service = SupabaseService()
        docs = service.get_documents(FAKE_CONN_ID)

    assert docs == []


def test_get_documents_fallback_title():
    """Rows with missing title fall back to 'Untitled'."""
    db_row = {
        "notion_page_id": "page-001",
        "title": None,
        "connection_id": FAKE_CONN_ID,
        "user_id": None,
        "content": None,
    }
    mock_client, mock_table = _mock_supabase_client()
    mock_table.execute.return_value = MagicMock(data=[db_row])

    with patch(
        "django_app.notion_auth.services.supabase_service.get_supabase_client",
        return_value=mock_client,
    ):
        service = SupabaseService()
        docs = service.get_documents(FAKE_CONN_ID)

    assert docs[0]["title"] == "Untitled"
