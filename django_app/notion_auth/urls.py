"""
django_app/notion_auth/urls.py
"""
from django.urls import path
from .views import (
    NotionConnectView,
    ValidateConnectionView,
    SaveNangoConnectionIdView,
    OAuthCallbackView,
)

app_name = "notion_auth"

urlpatterns = [
    # Public (requires Django auth)
    path("connect", NotionConnectView.as_view(), name="connect"),
    # Internal — kept for backward compatibility (no longer called by FastAPI)
    path("validate-connection", ValidateConnectionView.as_view(), name="validate-connection"),
    # Called by frontend after nango.auth() to persist Nango's assigned connection_id
    path("save-connection-id", SaveNangoConnectionIdView.as_view(), name="save-connection-id"),
    # OAuth callback — migrated from FastAPI
    path("oauth/callback", OAuthCallbackView.as_view(), name="oauth-callback"),
]
