"""
tests/test_nango_service.py

Unit tests for NangoService.
Mocks NangoClient to test business logic in isolation.
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from fastapi_app.services.nango_service import NangoService
from fastapi_app.utils.nango_client import NangoAuthError, NangoConnectionError
from fastapi_app.models.schemas import NangoConnectionData


MOCK_RAW_RESPONSE = {
    "connection_id": "conn-abc",
    "provider_config_key": "notion",
    "provider": "notion",
    "credentials": {"access_token": "ntn_secret_token"},
    "metadata": {"workspace": "My Workspace"},
}


@pytest.mark.asyncio
async def test_get_connection_parses_successfully():
    """Service extracts NangoConnectionData from raw Nango response."""
    mock_client = AsyncMock()
    mock_client.get_connection = AsyncMock(return_value=MOCK_RAW_RESPONSE)

    with patch(
        "fastapi_app.services.nango_service.NangoClient",
        return_value=MagicMock(
            __aenter__=AsyncMock(return_value=mock_client),
            __aexit__=AsyncMock(return_value=False),
        ),
    ):
        service = NangoService()
        result = await service.get_connection("conn-abc")

    assert isinstance(result, NangoConnectionData)
    assert result.connection_id == "conn-abc"
    assert result.provider_config_key == "notion"
    assert result.access_token == "ntn_secret_token"  # exists in model
    assert result.metadata == {"workspace": "My Workspace"}


@pytest.mark.asyncio
async def test_get_connection_missing_access_token_raises_value_error():
    """ValueError raised when Nango response has no access_token."""
    raw_without_token = {**MOCK_RAW_RESPONSE, "credentials": {}}

    mock_client = AsyncMock()
    mock_client.get_connection = AsyncMock(return_value=raw_without_token)

    with patch(
        "fastapi_app.services.nango_service.NangoClient",
        return_value=MagicMock(
            __aenter__=AsyncMock(return_value=mock_client),
            __aexit__=AsyncMock(return_value=False),
        ),
    ):
        service = NangoService()
        with pytest.raises(ValueError, match="missing access_token"):
            await service.get_connection("conn-abc")


@pytest.mark.asyncio
async def test_get_connection_propagates_nango_auth_error():
    """NangoAuthError from client is NOT swallowed — propagates to caller."""
    mock_client = AsyncMock()
    mock_client.get_connection = AsyncMock(side_effect=NangoAuthError("Bad key"))

    with patch(
        "fastapi_app.services.nango_service.NangoClient",
        return_value=MagicMock(
            __aenter__=AsyncMock(return_value=mock_client),
            __aexit__=AsyncMock(return_value=False),
        ),
    ):
        service = NangoService()
        with pytest.raises(NangoAuthError):
            await service.get_connection("conn-abc")


@pytest.mark.asyncio
async def test_access_token_excluded_from_serialization():
    """access_token must not appear in JSON output of NangoConnectionData."""
    mock_client = AsyncMock()
    mock_client.get_connection = AsyncMock(return_value=MOCK_RAW_RESPONSE)

    with patch(
        "fastapi_app.services.nango_service.NangoClient",
        return_value=MagicMock(
            __aenter__=AsyncMock(return_value=mock_client),
            __aexit__=AsyncMock(return_value=False),
        ),
    ):
        service = NangoService()
        result = await service.get_connection("conn-abc")

    serialized = result.model_dump()
    assert "access_token" not in serialized  # exclude=True was set
