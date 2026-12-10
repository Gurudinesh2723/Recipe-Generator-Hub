"""Vercel entry point: serves the Django app in recipe_generator/ as one Python function."""
import os
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent / "recipe_generator"
sys.path.insert(0, str(PROJECT_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "recipe_generator.settings")

from django.core.wsgi import get_wsgi_application  # noqa: E402

app = get_wsgi_application()
