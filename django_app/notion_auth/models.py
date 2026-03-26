"""
django_app/notion_auth/models.py

NotionConnection: maps a Django user to a Nango connection_id.

Designed to be extended later with:
  - access_token (encrypted field)
  - token_metadata (JSONField)
  - sync_status (CharField / IntegerField)
  - last_synced_at (DateTimeField)
"""
import uuid
from django.db import models
from django.conf import settings


class NotionConnection(models.Model):
    """
    Stores the Nango connection_id associated with a Django user.

    The connection_id is the primary key used in all Nango API calls.
    The actual access token NEVER lives here — it is retrieved from
    Nango on demand and used server-side only.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notion_connection",
        help_text="The Django user who initiated this OAuth flow.",
    )
    connection_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        db_index=True,
        editable=False,
        help_text="Unique identifier sent to Nango as connection_id.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # ── Extension points ──────────────────────────────────────────────────────
    # Uncomment when ready to cache token metadata (encrypted in production):
    # token_metadata = models.JSONField(null=True, blank=True)
    # is_active = models.BooleanField(default=True)
    # last_synced_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Notion Connection"
        verbose_name_plural = "Notion Connections"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"NotionConnection(user={self.user_id}, connection_id={self.connection_id})"

    def connection_id_str(self) -> str:
        """Returns connection_id as a plain string for use in API calls."""
        return str(self.connection_id)
