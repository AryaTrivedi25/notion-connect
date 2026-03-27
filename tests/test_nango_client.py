"""
tests/test_nango_client.py

Unit tests for the Django sync NangoClient.
Uses 'responses' to mock requests calls — no real HTTP traffic.
"""
import pytest
import responses as responses_lib
import requests

from django_app.notion_auth.utils.nango_client import (
    NangoClient,
    NangoAuthError,
    NangoConnectionError,
    NangoServerError,
)


NANGO_BASE = "https://api.nango.dev"

MOCK_CONNECTION_RESPONSE = {
    "connection_id": "test-conn-123",
    "provider_config_key": "notion",
    "provider": "notion",
    "credentials": {"access_token": "secret-notion-token"},
    "metadata": None,
}


@responses_lib.activate
def test_get_connection_success():
    """Successful 200 response from Nango returns parsed dict."""
    responses_lib.add(
        responses_lib.GET,
        f"{NANGO_BASE}/connection/test-conn-123",
        json=MOCK_CONNECTION_RESPONSE,
        status=200,
    )

    client = NangoClient()
    result = client.get_connection("test-conn-123")

    assert result["connection_id"] == "test-conn-123"
    assert result["credentials"]["access_token"] == "secret-notion-token"


@responses_lib.activate
def test_get_connection_auth_error_raises_nango_auth_error():
    """401 from Nango → NangoAuthError (bad secret key)."""
    responses_lib.add(
        responses_lib.GET,
        f"{NANGO_BASE}/connection/test-conn-123",
        json={"error": "Unauthorized"},
        status=401,
    )

    client = NangoClient()
    with pytest.raises(NangoAuthError):
        client.get_connection("test-conn-123")


@responses_lib.activate
def test_get_connection_not_found_raises_nango_connection_error():
    """404 from Nango → NangoConnectionError (connection_id not found)."""
    responses_lib.add(
        responses_lib.GET,
        f"{NANGO_BASE}/connection/unknown-id",
        json={"error": "Not found"},
        status=404,
    )

    client = NangoClient()
    with pytest.raises(NangoConnectionError):
        client.get_connection("unknown-id")


@responses_lib.activate
def test_get_connection_server_error_raises_nango_server_error():
    """5xx from Nango → NangoServerError."""
    # Add multiple responses to cover retry attempts (3 retries configured)
    for _ in range(4):
        responses_lib.add(
            responses_lib.GET,
            f"{NANGO_BASE}/connection/conn-id",
            body="Service Unavailable",
            status=503,
        )

    client = NangoClient()
    with pytest.raises(NangoServerError):
        client.get_connection("conn-id")


@responses_lib.activate
def test_proxy_post_success():
    """Successful proxy POST returns parsed JSON from Notion."""
    proxy_response = {"results": [{"id": "page-1", "object": "page"}], "has_more": False}
    responses_lib.add(
        responses_lib.POST,
        f"{NANGO_BASE}/proxy/v1/search",
        json=proxy_response,
        status=200,
    )

    client = NangoClient()
    result = client.proxy_post(
        connection_id="conn-abc",
        endpoint="v1/search",
        json_body={"page_size": 1},
    )

    assert result["results"][0]["id"] == "page-1"


@responses_lib.activate
def test_proxy_post_auth_error():
    """401 on proxy call → NangoAuthError."""
    responses_lib.add(
        responses_lib.POST,
        f"{NANGO_BASE}/proxy/v1/search",
        json={"error": "Unauthorized"},
        status=401,
    )

    client = NangoClient()
    with pytest.raises(NangoAuthError):
        client.proxy_post(connection_id="conn-abc", endpoint="v1/search")


@responses_lib.activate
def test_proxy_post_connection_error():
    """404 on proxy call → NangoConnectionError."""
    responses_lib.add(
        responses_lib.POST,
        f"{NANGO_BASE}/proxy/v1/search",
        json={"error": "Connection not found"},
        status=404,
    )

    client = NangoClient()
    with pytest.raises(NangoConnectionError):
        client.proxy_post(connection_id="bad-conn", endpoint="v1/search")
