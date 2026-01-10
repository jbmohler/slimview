"""Configuration from environment variables."""

import os

SECRET_KEY = os.environ.get("SLIMVIEW_SECRET_KEY", "dev-secret-key-change-me")
DIGIKAM_DB = os.environ.get("SLIMVIEW_DIGIKAM_DB", "/data/digikam4.db")
PHOTOS_ROOT = os.environ.get("SLIMVIEW_PHOTOS_ROOT", "/photos")
CACHE_DIR = os.environ.get("SLIMVIEW_CACHE_DIR", "/cache")
TOKENS_FILE = os.environ.get("SLIMVIEW_TOKENS_FILE", "/config/tokens.json")
BASE_PATH = os.environ.get("SLIMVIEW_BASE_PATH", "").rstrip("/")
