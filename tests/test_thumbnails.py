"""Tests for thumbnail generator."""

from pathlib import Path

from app import config
from app import digikam
from app import thumbnails


class TestGetThumbnailPath:
    def test_returns_path_in_cache_dir(self):
        path = thumbnails.get_thumbnail_path(photo_id=1, album_id=2)
        assert config.CACHE_DIR in str(path)
        assert "2" in str(path)  # album_id in path
        assert "1.jpg" in str(path)  # photo_id in filename


class TestGenerateThumbnail:
    def test_generates_thumbnail_from_valid_source(self):
        # Get a real photo from dev data
        albums = digikam.get_albums()
        photos = digikam.get_photos(albums[0].id)
        source_path = digikam.get_photo_path(photos[0].id)

        dest_path = Path(config.CACHE_DIR) / "test_thumb.jpg"

        result = thumbnails.generate_thumbnail(source_path, dest_path)
        assert result is True
        assert dest_path.exists()

        # Verify it's smaller than original
        assert dest_path.stat().st_size < source_path.stat().st_size

    def test_returns_false_for_missing_source(self):
        dest_path = Path(config.CACHE_DIR) / "nonexistent_thumb.jpg"
        result = thumbnails.generate_thumbnail(
            Path("/nonexistent/photo.jpg"), dest_path
        )
        assert result is False
        assert not dest_path.exists()


class TestGetOrCreateThumbnail:
    def test_creates_thumbnail_on_first_call(self):
        albums = digikam.get_albums()
        photos = digikam.get_photos(albums[0].id)
        photo = photos[0]
        source_path = digikam.get_photo_path(photo.id)

        # Clean any existing thumbnail
        thumb_path = thumbnails.get_thumbnail_path(photo.id, albums[0].id)
        if thumb_path.exists():
            thumb_path.unlink()

        result = thumbnails.get_or_create_thumbnail(
            photo.id, albums[0].id, source_path
        )
        assert result is not None
        assert result.exists()

    def test_returns_cached_thumbnail_on_second_call(self):
        albums = digikam.get_albums()
        photos = digikam.get_photos(albums[0].id)
        photo = photos[1]  # Use different photo
        source_path = digikam.get_photo_path(photo.id)

        # First call creates
        result1 = thumbnails.get_or_create_thumbnail(
            photo.id, albums[0].id, source_path
        )
        mtime1 = result1.stat().st_mtime

        # Second call returns cached
        result2 = thumbnails.get_or_create_thumbnail(
            photo.id, albums[0].id, source_path
        )
        mtime2 = result2.stat().st_mtime

        assert result1 == result2
        assert mtime1 == mtime2  # File wasn't regenerated

    def test_returns_none_for_missing_source(self):
        result = thumbnails.get_or_create_thumbnail(
            photo_id=99999,
            album_id=99999,
            source_path=Path("/nonexistent/photo.jpg"),
        )
        assert result is None
