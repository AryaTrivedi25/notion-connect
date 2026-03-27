"""
tests/conftest.py

Shared pytest configuration.
pytest-django reads DJANGO_SETTINGS_MODULE from pytest.ini automatically.
We only need to provide stubs for required env vars before Django initialises.
"""
import os

# Minimal env stubs so Django settings doesn't raise on missing required vars
os.environ.setdefault("NANGO_SECRET_KEY", "test-secret")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-django-secret-key")
os.environ.setdefault("DJANGO_INTERNAL_SECRET", "test-internal-secret")
os.environ.setdefault("SUPABASE_URL", "https://fake.supabase.co")
os.environ.setdefault("SUPABASE_SERVICE_ROLE_KEY", "fake-service-role-key")
