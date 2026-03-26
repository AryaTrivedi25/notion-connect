"""
django_app/notion_auth/admin.py
"""
from django.contrib import admin
from .models import NotionConnection


@admin.register(NotionConnection)
class NotionConnectionAdmin(admin.ModelAdmin):
    list_display = ("user", "connection_id", "created_at", "updated_at")
    list_filter = ("created_at",)
    search_fields = ("user__username", "user__email", "connection_id")
    readonly_fields = ("connection_id", "created_at", "updated_at")
    ordering = ("-created_at",)
