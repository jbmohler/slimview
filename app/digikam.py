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


def get_albums() -> list[Album]:
    """Get all albums with photo counts, sorted by path."""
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
            WHERE a.relativePath != '/'
            GROUP BY a.id
            HAVING photo_count > 0
            ORDER BY a.relativePath
        """)
        albums = []
        for row in cur:
            path = row["relativePath"]
            # Extract name from path (last component)
            name = row["caption"] or path.rstrip("/").split("/")[-1]
            albums.append(Album(
                id=row["id"],
                path=path,
                name=name,
                photo_count=row["photo_count"],
                date=row["date"],
            ))
        return albums
    finally:
        conn.close()


def get_album(album_id: int) -> Album | None:
    """Get single album by ID."""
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
