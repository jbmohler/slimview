"""Pytest configuration - sets up test environment."""

import os
import shutil
import tempfile
from pathlib import Path

# Set up test environment BEFORE any app imports happen
TEST_DIR = Path(__file__).parent.parent / "dev"
TEMP_CACHE = tempfile.mkdtemp(prefix="slimview_test_")

os.environ["SLIMVIEW_DIGIKAM_DB"] = str(TEST_DIR / "digikam4.db")
os.environ["SLIMVIEW_PHOTOS_ROOT"] = str(TEST_DIR / "photos")
os.environ["SLIMVIEW_CACHE_DIR"] = TEMP_CACHE
os.environ["SLIMVIEW_TOKENS_FILE"] = str(TEST_DIR / "tokens.json")
os.environ["SLIMVIEW_CONFIG_FILE"] = str(TEST_DIR / "slimview.json")


def pytest_sessionfinish(session, exitstatus):
    """Clean up temp directory after all tests."""
    shutil.rmtree(TEMP_CACHE, ignore_errors=True)
