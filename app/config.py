"""Configuration from environment variables and JSON config file."""

import json
import os
import pathlib

SECRET_KEY = os.environ.get("SLIMVIEW_SECRET_KEY", "dev-secret-key-change-me")
DIGIKAM_DB = os.environ.get("SLIMVIEW_DIGIKAM_DB", "/data/digikam4.db")
PHOTOS_ROOT = os.environ.get("SLIMVIEW_PHOTOS_ROOT", "/photos")
CACHE_DIR = os.environ.get("SLIMVIEW_CACHE_DIR", "/cache")
TOKENS_FILE = os.environ.get("SLIMVIEW_TOKENS_FILE", "/config/tokens.json")
CONFIG_FILE = os.environ.get("SLIMVIEW_CONFIG_FILE", "/config/slimview.json")
BASE_PATH = os.environ.get("SLIMVIEW_BASE_PATH", "").rstrip("/")


def _load_json_config() -> dict:
    """Load configuration from JSON file if it exists."""
    config_path = pathlib.Path(CONFIG_FILE)
    if config_path.exists():
        try:
            return json.loads(config_path.read_text())
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


_json_config = _load_json_config()

# Gallery title from JSON config, defaults to "Photos"
GALLERY_TITLE = _json_config.get("gallery_title", "Photos")
