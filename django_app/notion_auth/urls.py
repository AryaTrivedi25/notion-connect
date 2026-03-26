"""
django_app/notion_auth/urls.py
"""
from django.urls import path
from .views import NotionConnectView, ValidateConnectionView, SaveNangoConnectionIdView

app_name = "notion_auth"

urlpatterns = [
    # Public (requires Django auth)
    path("connect", NotionConnectView.as_view(), name="connect"),
    # Internal only — called by FastAPI with shared secret
    path("validate-connection", ValidateConnectionView.as_view(), name="validate-connection"),
    # Called by frontend after nango.auth() to persist Nango's assigned connection_id
    path("save-connection-id", SaveNangoConnectionIdView.as_view(), name="save-connection-id"),
]
