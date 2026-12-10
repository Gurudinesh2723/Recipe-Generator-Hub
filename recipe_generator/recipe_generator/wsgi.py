"""
WSGI config for recipe_generator project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.1/howto/deployment/wsgi/
"""

import os
import sys
from pathlib import Path

# Make the Django project folder importable when the app is started from the
# repository root (as Vercel does), not only from recipe_generator/.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from django.core.wsgi import get_wsgi_application  # noqa: E402

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'recipe_generator.settings')

application = get_wsgi_application()
app = application  # name Vercel's Python runtime looks for
