"""
django_app/notion_auth/serializers.py

DRF serializers for the notion_auth app.
"""
from rest_framework import serializers
from .models import NotionConnection


class NotionConnectURLSerializer(serializers.Serializer):
    """
    Response serializer for GET /auth/notion/connect.
    Returns the Nango OAuth URL the frontend should redirect to.
    """
    connect_url = serializers.URLField(read_only=True)
    connection_id = serializers.UUIDField(read_only=True)


class ConnectionValidationSerializer(serializers.Serializer):
    """
    Request serializer for the internal validation endpoint.
    """
    connection_id = serializers.UUIDField()


class ConnectionValidationResponseSerializer(serializers.Serializer):
    """Response for the internal validation endpoint."""
    valid = serializers.BooleanField()
    user_id = serializers.IntegerField(allow_null=True)


# ── Migrated from FastAPI ─────────────────────────────────────────────────────

class OAuthCallbackResponseSerializer(serializers.Serializer):
    """
    Public response for GET /oauth/callback.
    Access token is NEVER included here.
    """
    connection_id = serializers.CharField()
    provider = serializers.CharField()
    valid = serializers.BooleanField()
    has_data = serializers.BooleanField()
    message = serializers.CharField()
    error_code = serializers.CharField(allow_null=True, required=False)


class NotionDocumentSerializer(serializers.Serializer):
    """A single Notion page returned by the API."""
    notion_page_id = serializers.CharField()
    title = serializers.CharField()
    connection_id = serializers.CharField()
    user_id = serializers.CharField(allow_null=True, required=False)
    content = serializers.DictField(allow_null=True, required=False)


class FetchNotionDataResponseSerializer(serializers.Serializer):
    """Response for GET /notion/fetch-notion-data and GET /notion/documents."""
    connection_id = serializers.CharField()
    documents = NotionDocumentSerializer(many=True)
    total = serializers.IntegerField()
    stored_in_db = serializers.BooleanField(default=False)
