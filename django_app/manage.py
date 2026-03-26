#!/usr/bin/env python
"""django_app/manage.py — Django management entrypoint."""
import os
import sys
from pathlib import Path


def main():
    # Ensure the project root (parent of django_app/) is on sys.path so that
    # "django_app.core.settings" is importable without setting PYTHONPATH.
    project_root = Path(__file__).resolve().parent.parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "django_app.core.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Ensure it is installed and your PYTHONPATH includes "
            "the project root."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
