"""
tests/conftest.py

Shared pytest fixtures and configuration.
"""
import os
import pytest

# Set minimal env vars before any module imports them
os.environ.setdefault("NANGO_SECRET_KEY", "test-secret")
os.environ.setdefault("DJANGO_INTERNAL_SECRET", "test-internal-secret")
os.environ.setdefault("DJANGO_VALIDATE_URL", "http://django-test/auth/notion/validate-connection")
