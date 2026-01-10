"""Tests for DigiKam database reader."""

from app import digikam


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
        # Top-level albums may have 0 photos but child albums
        assert album.photo_count >= 0 or album.child_count > 0

    def test_returns_root_level_albums_by_default(self):
        albums = digikam.get_albums()
        # Root-level albums are those without a parent album in the database
        # They should be returned when no parent_path is specified
        assert len(albums) > 0
        for album in albums:
            assert album.path.startswith("/")

    def test_returns_child_albums_with_parent_path(self):
        # Get top-level albums
        top_albums = digikam.get_albums()
        if top_albums:
            # Find an album with children
            parent = next((a for a in top_albums if a.child_count > 0), None)
            if parent:
                children = digikam.get_albums(parent_path=parent.path)
                assert len(children) > 0
                for child in children:
                    assert child.path.startswith(parent.path + "/")

    def test_child_count_is_valid(self):
        albums = digikam.get_albums()
        # Child count should be non-negative
        for album in albums:
            assert album.child_count >= 0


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


class TestGetBreadcrumbs:
    def test_returns_breadcrumbs_for_nested_path(self):
        # Get a nested album
        top_albums = digikam.get_albums()
        parent = next((a for a in top_albums if a.child_count > 0), None)
        if parent:
            children = digikam.get_albums(parent_path=parent.path)
            if children:
                breadcrumbs = digikam.get_breadcrumbs(children[0].path)
                assert len(breadcrumbs) >= 2
                # First breadcrumb is parent name
                assert breadcrumbs[0][1] == parent.path

    def test_returns_empty_for_root_path(self):
        breadcrumbs = digikam.get_breadcrumbs("/")
        assert breadcrumbs == []

    def test_returns_empty_for_empty_path(self):
        breadcrumbs = digikam.get_breadcrumbs("")
        assert breadcrumbs == []


class TestGetAlbumByPath:
    def test_returns_album_by_path(self):
        albums = digikam.get_albums()
        if albums:
            album = digikam.get_album_by_path(albums[0].path)
            assert album is not None
            assert album.id == albums[0].id

    def test_returns_none_for_invalid_path(self):
        album = digikam.get_album_by_path("/nonexistent/path")
        assert album is None
