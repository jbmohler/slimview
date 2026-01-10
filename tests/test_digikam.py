"""Tests for DigiKam database reader."""

import os
from pathlib import Path

# Set up test environment before importing app modules
TEST_DIR = Path(__file__).parent.parent / "dev"
os.environ["SLIMVIEW_DIGIKAM_DB"] = str(TEST_DIR / "digikam4.db")
os.environ["SLIMVIEW_PHOTOS_ROOT"] = str(TEST_DIR / "photos")

from app import digikam  # noqa: E402


class TestGetAlbums:
    def test_returns_list_of_albums(self):
        albums = digikam.get_albums()
        assert isinstance(albums, list)
        assert len(albums) > 0

    def test_albums_have_required_fields(self):
        albums = digikam.get_albums()
        album = albums[0]
        assert album.id > 0
        assert album.path.startswith("/")
        assert album.name
        assert album.photo_count > 0

    def test_albums_sorted_by_path(self):
        albums = digikam.get_albums()
        paths = [a.path for a in albums]
        assert paths == sorted(paths)

    def test_excludes_empty_albums(self):
        albums = digikam.get_albums()
        for album in albums:
            assert album.photo_count > 0


class TestGetAlbum:
    def test_returns_album_by_id(self):
        albums = digikam.get_albums()
        first_id = albums[0].id
        album = digikam.get_album(first_id)
        assert album is not None
        assert album.id == first_id

    def test_returns_none_for_invalid_id(self):
        album = digikam.get_album(99999)
        assert album is None


class TestGetPhotos:
    def test_returns_photos_for_album(self):
        albums = digikam.get_albums()
        photos = digikam.get_photos(albums[0].id)
        assert isinstance(photos, list)
        assert len(photos) > 0

    def test_photos_have_required_fields(self):
        albums = digikam.get_albums()
        photos = digikam.get_photos(albums[0].id)
        photo = photos[0]
        assert photo.id > 0
        assert photo.album_id == albums[0].id
        assert photo.filename.endswith(".jpg")

    def test_returns_empty_list_for_invalid_album(self):
        photos = digikam.get_photos(99999)
        assert photos == []


class TestGetPhoto:
    def test_returns_photo_by_id(self):
        albums = digikam.get_albums()
        photos = digikam.get_photos(albums[0].id)
        photo = digikam.get_photo(photos[0].id)
        assert photo is not None
        assert photo.id == photos[0].id

    def test_returns_none_for_invalid_id(self):
        photo = digikam.get_photo(99999)
        assert photo is None


class TestGetPhotoPath:
    def test_returns_path_for_valid_photo(self):
        albums = digikam.get_albums()
        photos = digikam.get_photos(albums[0].id)
        path = digikam.get_photo_path(photos[0].id)
        assert path is not None
        assert path.exists()
        assert path.suffix == ".jpg"

    def test_returns_none_for_invalid_id(self):
        path = digikam.get_photo_path(99999)
        assert path is None


class TestGetAlbumPath:
    def test_returns_path_for_valid_album(self):
        albums = digikam.get_albums()
        path = digikam.get_album_path(albums[0].id)
        assert path is not None
        assert path.exists()
        assert path.is_dir()

    def test_returns_none_for_invalid_id(self):
        path = digikam.get_album_path(99999)
        assert path is None
