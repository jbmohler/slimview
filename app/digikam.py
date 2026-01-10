"""DigiKam database reader (read-only)."""

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from . import config


@dataclass
class Album:
    id: int
    path: str
    name: str
    photo_count: int
    date: str | None = None
    child_count: int = 0  # Number of direct child albums


@dataclass
class Photo:
    id: int
    album_id: int
    filename: str
    date: str | None = None
    caption: str | None = None


def get_connection() -> sqlite3.Connection:
    """Get read-only connection to DigiKam database."""
    db_path = config.DIGIKAM_DB
    if not Path(db_path).exists():
        raise FileNotFoundError(f"DigiKam database not found: {db_path}")
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def get_albums(parent_path: str | None = None) -> list[Album]:
    """Get albums, optionally filtered to direct children of parent_path.

    Args:
        parent_path: If None, returns top-level albums. Otherwise returns
                     direct children of the specified path.

    Returns:
        List of albums with photo counts and child counts.
    """
    conn = get_connection()
    try:
        # First, get all albums with their photo counts
        cur = conn.execute("""
            SELECT
                a.id,
                a.relativePath,
                a.caption,
                a.date,
                COUNT(i.id) as photo_count
            FROM Albums a
            LEFT JOIN Images i ON i.album = a.id
            WHERE a.relativePath != '/'
            GROUP BY a.id
            ORDER BY a.relativePath
        """)

        all_albums = {}
        for row in cur:
            path = row["relativePath"]
            all_albums[path] = {
                "id": row["id"],
                "path": path,
                "caption": row["caption"],
                "date": row["date"],
                "photo_count": row["photo_count"],
            }

        # Calculate child counts and filter by parent
        albums = []
        parent_prefix = (parent_path or "").rstrip("/")

        for path, data in all_albums.items():
            # Calculate child count (how many albums have this path as parent)
            child_count = 0
            for other_path in all_albums:
                if other_path != path and other_path.startswith(path + "/"):
                    # Check if it's a direct child
                    remainder = other_path[len(path) + 1:]
                    if "/" not in remainder:
                        child_count += 1

            # Check if this album should be included
            if parent_prefix:
                # Looking for direct children of parent_prefix
                if not path.startswith(parent_prefix + "/"):
                    continue
                remainder = path[len(parent_prefix) + 1:]
                if "/" in remainder:
                    continue  # Not a direct child
            else:
                # Looking for root-level albums (albums with no parent in DB)
                # Find the parent path of this album
                last_slash = path.rfind("/")
                if last_slash <= 0:
                    # This is a depth-1 album like /2020, include it
                    pass
                else:
                    # Check if parent path exists in DB
                    parent = path[:last_slash]
                    if parent in all_albums:
                        continue  # Has a parent, skip

            # Only include if has photos or children
            if data["photo_count"] == 0 and child_count == 0:
                continue

            name = data["caption"] or path.rstrip("/").split("/")[-1]
            albums.append(Album(
                id=data["id"],
                path=path,
                name=name,
                photo_count=data["photo_count"],
                date=data["date"],
                child_count=child_count,
            ))

        return albums
    finally:
        conn.close()


def get_album_by_path(path: str) -> Album | None:
    """Get album by its relative path."""
    conn = get_connection()
    try:
        cur = conn.execute("""
            SELECT
                a.id,
                a.relativePath,
                a.caption,
                a.date,
                COUNT(i.id) as photo_count
            FROM Albums a
            LEFT JOIN Images i ON i.album = a.id
            WHERE a.relativePath = ?
            GROUP BY a.id
        """, (path,))
        row = cur.fetchone()
        if not row:
            return None
        name = row["caption"] or path.rstrip("/").split("/")[-1]
        return Album(
            id=row["id"],
            path=path,
            name=name,
            photo_count=row["photo_count"],
            date=row["date"],
        )
    finally:
        conn.close()


def get_breadcrumbs(path: str) -> list[tuple[str, str, int | None]]:
    """Get breadcrumb trail for a path.

    Returns list of (name, path, album_id) tuples from root to current.
    album_id is None for paths that don't correspond to actual albums.
    """
    if not path or path == "/":
        return []

    conn = get_connection()
    try:
        # Build all ancestor paths
        parts = path.strip("/").split("/")
        breadcrumbs = []

        for i, part in enumerate(parts):
            ancestor_path = "/" + "/".join(parts[: i + 1])
            # Look up album for this path
            cur = conn.execute(
                "SELECT id FROM Albums WHERE relativePath = ?",
                (ancestor_path,),
            )
            row = cur.fetchone()
            album_id = row["id"] if row else None
            breadcrumbs.append((part, ancestor_path, album_id))

        return breadcrumbs
    finally:
        conn.close()


def get_album(album_id: int) -> Album | None:
    """Get single album by ID with child count."""
    conn = get_connection()
    try:
        cur = conn.execute("""
            SELECT
                a.id,
                a.relativePath,
                a.caption,
                a.date,
                COUNT(i.id) as photo_count
            FROM Albums a
            LEFT JOIN Images i ON i.album = a.id
            WHERE a.id = ?
            GROUP BY a.id
        """, (album_id,))
        row = cur.fetchone()
        if not row:
            return None
        path = row["relativePath"]

        # Count direct children
        child_cur = conn.execute("""
            SELECT COUNT(*) as child_count
            FROM Albums
            WHERE relativePath LIKE ? || '/%'
              AND relativePath NOT LIKE ? || '/%/%'
              AND relativePath != ?
        """, (path, path, path))
        child_row = child_cur.fetchone()
        child_count = child_row["child_count"] if child_row else 0

        name = row["caption"] or path.rstrip("/").split("/")[-1]
        return Album(
            id=row["id"],
            path=path,
            name=name,
            photo_count=row["photo_count"],
            date=row["date"],
            child_count=child_count,
        )
    finally:
        conn.close()


def get_photos(album_id: int) -> list[Photo]:
    """Get all photos in an album with metadata."""
    conn = get_connection()
    try:
        cur = conn.execute("""
            SELECT
                i.id,
                i.album,
                i.name,
                info.creationDate,
                c.comment
            FROM Images i
            LEFT JOIN ImageInformation info ON info.imageid = i.id
            LEFT JOIN ImageComments c ON c.imageid = i.id AND c.type = 1
            WHERE i.album = ?
            ORDER BY info.creationDate, i.name
        """, (album_id,))
        photos = []
        for row in cur:
            photos.append(Photo(
                id=row["id"],
                album_id=row["album"],
                filename=row["name"],
                date=row["creationDate"],
                caption=row["comment"],
            ))
        return photos
    finally:
        conn.close()


def get_photo(photo_id: int) -> Photo | None:
    """Get single photo by ID."""
    conn = get_connection()
    try:
        cur = conn.execute("""
            SELECT
                i.id,
                i.album,
                i.name,
                info.creationDate,
                c.comment
            FROM Images i
            LEFT JOIN ImageInformation info ON info.imageid = i.id
            LEFT JOIN ImageComments c ON c.imageid = i.id AND c.type = 1
            WHERE i.id = ?
        """, (photo_id,))
        row = cur.fetchone()
        if not row:
            return None
        return Photo(
            id=row["id"],
            album_id=row["album"],
            filename=row["name"],
            date=row["creationDate"],
            caption=row["comment"],
        )
    finally:
        conn.close()


def get_photo_path(photo_id: int) -> Path | None:
    """Get full filesystem path for a photo."""
    conn = get_connection()
    try:
        cur = conn.execute("""
            SELECT a.relativePath, i.name
            FROM Images i
            JOIN Albums a ON i.album = a.id
            WHERE i.id = ?
        """, (photo_id,))
        row = cur.fetchone()
        if not row:
            return None
        return Path(config.PHOTOS_ROOT) / row["relativePath"].lstrip("/") / row["name"]
    finally:
        conn.close()


def get_album_path(album_id: int) -> Path | None:
    """Get full filesystem path for an album directory."""
    conn = get_connection()
    try:
        cur = conn.execute("""
            SELECT relativePath FROM Albums WHERE id = ?
        """, (album_id,))
        row = cur.fetchone()
        if not row:
            return None
        return Path(config.PHOTOS_ROOT) / row["relativePath"].lstrip("/")
    finally:
        conn.close()
