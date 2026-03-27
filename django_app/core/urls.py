"""
django_app/core/urls.py — Root URL configuration.
"""
from django.contrib import admin
from django.urls import path, include
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    """GET /health — simple liveness probe (replaces FastAPI /health)."""
    return Response({"status": "ok", "service": "notion-django"})


urlpatterns = [
    path("admin/", admin.site.urls),

    # ── Auth / connection management (Django-native) ───────────────────────────
    # /auth/notion/connect
    # /auth/notion/validate-connection
    # /auth/notion/save-connection-id
    # /auth/notion/oauth/callback  (also available at /oauth/callback below)
    path("auth/notion/", include("django_app.notion_auth.urls")),

    # ── OAuth callback — same path the frontend uses (was FastAPI /oauth/...) ─
    # /oauth/callback?connection_id=<uuid>
    path("oauth/", include("django_app.notion_auth.oauth_urls")),

    # ── Notion data endpoints (was FastAPI /notion/...) ───────────────────────
    # /notion/fetch-notion-data?connection_id=<uuid>
    # /notion/documents?connection_id=<uuid>
    path("notion/", include("django_app.notion_auth.notion_urls")),

    # ── Health check ──────────────────────────────────────────────────────────
    path("health", health_check, name="health"),

    # ── DRF token auth ────────────────────────────────────────────────────────
    path("api-token-auth/", include("rest_framework.urls")),
]
