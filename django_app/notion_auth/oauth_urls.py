"""
django_app/notion_auth/oauth_urls.py

URL patterns for the OAuth callback endpoint, mounted at /oauth/ in core/urls.py.
Mirrors the FastAPI route: GET /oauth/callback
"""
from django.urls import path
from .views import OAuthCallbackView

urlpatterns = [
    path("callback", OAuthCallbackView.as_view(), name="oauth-callback-root"),
]
