"""
tests/test_nango_client.py

Unit tests for NangoClient.
Uses respx to mock httpx calls — no real HTTP traffic.
"""
import pytest
import respx
import httpx

from fastapi_app.utils.nango_client import (
    NangoClient,
    NangoAuthError,
    NangoConnectionError,
    NangoServerError,
)


MOCK_CONNECTION_RESPONSE = {
    "connection_id": "test-conn-123",
    "provider_config_key": "notion",
    "provider": "notion",
    "credentials": {"access_token": "secret-notion-token"},
    "metadata": None,
}


@pytest.mark.asyncio
async def test_get_connection_success():
    """Successful 200 response returns parsed dict."""
    with respx.mock(base_url="https://api.nango.dev") as mock:
        mock.get("/connection/test-conn-123").mock(
            return_value=httpx.Response(200, json=MOCK_CONNECTION_RESPONSE)
        )

        async with NangoClient() as client:
            result = await client.get_connection("test-conn-123")

    assert result["connection_id"] == "test-conn-123"
    assert result["credentials"]["access_token"] == "secret-notion-token"


@pytest.mark.asyncio
async def test_get_connection_auth_error_raises_nango_auth_error():
    """401 → NangoAuthError (bad secret key)."""
    with respx.mock(base_url="https://api.nango.dev") as mock:
        mock.get("/connection/test-conn-123").mock(
            return_value=httpx.Response(401, json={"error": "Unauthorized"})
        )

        with pytest.raises(NangoAuthError):
            async with NangoClient() as client:
                await client.get_connection("test-conn-123")


@pytest.mark.asyncio
async def test_get_connection_not_found_raises_nango_connection_error():
    """404 → NangoConnectionError (connection_id not in Nango)."""
    with respx.mock(base_url="https://api.nango.dev") as mock:
        mock.get("/connection/unknown-id").mock(
            return_value=httpx.Response(404, json={"error": "Not found"})
        )

        with pytest.raises(NangoConnectionError):
            async with NangoClient() as client:
                await client.get_connection("unknown-id")


@pytest.mark.asyncio
async def test_get_connection_server_error_raises_after_retries():
    """
    5xx → NangoServerError after retry exhaustion.
    We disable retries via patching stop to stop_after_attempt(1).
    """
    import fastapi_app.utils.nango_client as nango_module
    from unittest.mock import patch
    from tenacity import stop_after_attempt

    with respx.mock(base_url="https://api.nango.dev") as mock:
        mock.get("/connection/conn-id").mock(
            return_value=httpx.Response(503, text="Service Unavailable")
        )

        # Patch the retry stop condition to avoid 3-attempt delay in tests
        with patch.object(
            NangoClient.get_connection,
            "retry",
            NangoClient.get_connection.retry.copy(stop=stop_after_attempt(1)),
        ):
            with pytest.raises(NangoServerError):
                async with NangoClient() as client:
                    await client.get_connection("conn-id")
