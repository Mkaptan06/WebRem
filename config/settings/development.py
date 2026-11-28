"""Yerel geliştirme ayarları."""
import os

from .base import *  # noqa: F403


DEBUG = os.environ.get("DEBUG", "True").lower() == "true"
if DEBUG:
    SESSION_COOKIE_SECURE = False
    CSRF_COOKIE_SECURE = False
