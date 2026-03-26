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
    Request serializer for the internal validation endpoint
    (called by FastAPI to verify a connection_id belongs to a real user).
    """
    connection_id = serializers.UUIDField()


class ConnectionValidationResponseSerializer(serializers.Serializer):
    """Response for the internal validation endpoint."""
    valid = serializers.BooleanField()
    user_id = serializers.IntegerField(allow_null=True)
