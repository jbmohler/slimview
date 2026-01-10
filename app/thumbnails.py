"""Thumbnail generation and caching."""

from pathlib import Path

from PIL import Image
from PIL import ImageOps

from . import config

THUMB_SIZE = (300, 300)
THUMB_QUALITY = 80


def get_cache_dir() -> Path:
    """Get thumbnail cache directory, creating if needed."""
    cache_dir = Path(config.CACHE_DIR) / "thumbs"
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir


def get_thumbnail_path(photo_id: int, album_id: int) -> Path:
    """Get path where thumbnail should be cached."""
    return get_cache_dir() / str(album_id) / f"{photo_id}.jpg"


def generate_thumbnail(source_path: Path, dest_path: Path) -> bool:
    """
    Generate a thumbnail from source image.

    Returns True if successful, False if source missing or error.
    """
    if not source_path.exists():
        return False

    try:
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        with Image.open(source_path) as img:
            # Handle EXIF orientation
            img = ImageOps.exif_transpose(img)

            # Convert to RGB if necessary (handles RGBA, palette, etc.)
            if img.mode not in ("RGB", "L"):
                img = img.convert("RGB")

            # Thumbnail maintains aspect ratio
            img.thumbnail(THUMB_SIZE, Image.Resampling.LANCZOS)

            # Save as JPEG
            img.save(dest_path, "JPEG", quality=THUMB_QUALITY)

        return True

    except Exception:
        # Log error in production, for now just return False
        return False


def get_or_create_thumbnail(photo_id: int, album_id: int, source_path: Path) -> Path | None:
    """
    Get thumbnail path, generating if needed.

    Returns path to thumbnail, or None if generation failed.
    """
    thumb_path = get_thumbnail_path(photo_id, album_id)

    if thumb_path.exists():
        return thumb_path

    if generate_thumbnail(source_path, thumb_path):
        return thumb_path

    return None
