"""WSGI config for salt-manager."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "saltmanager.settings")

application = get_wsgi_application()
