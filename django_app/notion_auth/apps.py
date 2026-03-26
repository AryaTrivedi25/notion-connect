"""
django_app/notion_auth/apps.py
"""
from django.apps import AppConfig


class NotionAuthConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "django_app.notion_auth"
    verbose_name = "Notion Auth"
