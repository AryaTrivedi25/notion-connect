"""
django_app/notion_auth/notion_urls.py

URL patterns for the Notion data endpoints migrated from FastAPI.
Mounted at: /notion/ in core/urls.py
"""
from django.urls import path
from .views import FetchNotionDataView, GetStoredDocumentsView

urlpatterns = [
    path("fetch-notion-data", FetchNotionDataView.as_view(), name="fetch-notion-data"),
    path("documents", GetStoredDocumentsView.as_view(), name="notion-documents"),
]
