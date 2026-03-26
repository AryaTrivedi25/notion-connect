"""
django_app/core/urls.py — Root URL configuration.
"""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    # Notion OAuth endpoints
    path("auth/notion/", include("django_app.notion_auth.urls")),
    # DRF token auth (obtain token via POST /api-token-auth/)
    path("api-token-auth/", include("rest_framework.urls")),
]
