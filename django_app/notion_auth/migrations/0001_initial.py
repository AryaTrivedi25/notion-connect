"""
django_app/notion_auth/migrations/0001_initial.py

Initial migration for NotionConnection model.
"""
import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="NotionConnection",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "user",
                    models.OneToOneField(
                        help_text="The Django user who initiated this OAuth flow.",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="notion_connection",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "connection_id",
                    models.UUIDField(
                        db_index=True,
                        default=uuid.uuid4,
                        editable=False,
                        help_text="Unique identifier sent to Nango as connection_id.",
                        unique=True,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "verbose_name": "Notion Connection",
                "verbose_name_plural": "Notion Connections",
                "ordering": ["-created_at"],
            },
        ),
    ]
