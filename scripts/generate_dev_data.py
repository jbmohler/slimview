#!/usr/bin/env python3
"""Generate synthetic dev data for SlimView testing."""

import random
import sqlite3
import sys
from datetime import datetime
from datetime import timedelta
from pathlib import Path

# Add PIL check
try:
    from PIL import Image
    from PIL import ImageDraw
    from PIL import ImageFont
except ImportError:
    print("Pillow not installed. Run: ./venv/bin/pip install pillow")
    sys.exit(1)


DEV_DIR = Path(__file__).parent.parent / "dev"
PHOTOS_DIR = DEV_DIR / "photos"
DB_PATH = DEV_DIR / "digikam4.db"

# Sample album structure: (relative_path, title, num_photos)
ALBUMS = [
    ("/2020/Summer Vacation", "Summer Vacation 2020", 12),
    ("/2020/Thanksgiving", "Thanksgiving 2020", 8),
    ("/2021/New Years", "New Years 2021", 5),
    ("/2021/Spring Garden", "Spring Garden", 15),
    ("/2021/Christmas", "Christmas 2021", 10),
    ("/2022/Beach Trip", "Beach Trip", 20),
    ("/2022/Birthday Party", "Dad's 60th Birthday", 18),
    ("/2023/Graduation", "Emma's Graduation", 25),
    ("/2023/Fall Colors", "Fall Colors Hike", 14),
    ("/2024/New Years", "New Years 2024", 6),
]

# Sample captions
CAPTIONS = [
    "Family gathering",
    "Beautiful sunset",
    "Kids playing",
    "Group photo",
    "The view from here",
    "Candid moment",
    "Delicious food",
    "Fun times",
    None,  # Some photos have no caption
    None,
    None,
]

# Colors for placeholder images
COLORS = [
    "#2d5a27", "#1e3a5f", "#5c3d2e", "#4a3728", "#2e4a3a",
    "#3d4a5c", "#5a4a3d", "#3a5c4a", "#4a3d5c", "#5c4a4a",
    "#27455a", "#5a2745", "#455a27", "#3d5c4a", "#4a5c3d",
]


def create_database():
    """Create DigiKam database with required schema."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Albums table
    cur.execute("""
        CREATE TABLE Albums (
            id INTEGER PRIMARY KEY,
            relativePath TEXT NOT NULL,
            date TEXT,
            caption TEXT,
            collection TEXT
        )
    """)

    # Images table
    cur.execute("""
        CREATE TABLE Images (
            id INTEGER PRIMARY KEY,
            album INTEGER NOT NULL,
            name TEXT NOT NULL,
            status INTEGER DEFAULT 1,
            category INTEGER DEFAULT 1,
            modificationDate TEXT,
            fileSize INTEGER,
            uniqueHash TEXT,
            FOREIGN KEY (album) REFERENCES Albums(id)
        )
    """)

    # ImageInformation table (dates, dimensions, etc)
    cur.execute("""
        CREATE TABLE ImageInformation (
            imageid INTEGER PRIMARY KEY,
            creationDate TEXT,
            digitizationDate TEXT,
            orientation INTEGER DEFAULT 1,
            width INTEGER,
            height INTEGER,
            format TEXT,
            colorDepth INTEGER,
            colorModel INTEGER,
            FOREIGN KEY (imageid) REFERENCES Images(id)
        )
    """)

    # ImageComments table (captions)
    cur.execute("""
        CREATE TABLE ImageComments (
            id INTEGER PRIMARY KEY,
            imageid INTEGER NOT NULL,
            type INTEGER NOT NULL,
            language TEXT,
            author TEXT,
            date TEXT,
            comment TEXT,
            FOREIGN KEY (imageid) REFERENCES Images(id)
        )
    """)

    # AlbumRoots table (collection roots)
    cur.execute("""
        CREATE TABLE AlbumRoots (
            id INTEGER PRIMARY KEY,
            label TEXT,
            status INTEGER DEFAULT 0,
            type INTEGER DEFAULT 1,
            identifier TEXT,
            specificPath TEXT
        )
    """)

    # Insert a root
    cur.execute("""
        INSERT INTO AlbumRoots (id, label, status, type, identifier, specificPath)
        VALUES (1, 'Photos', 0, 1, 'uuid-placeholder', '/')
    """)

    # Insert root album
    cur.execute("""
        INSERT INTO Albums (id, relativePath, date, caption, collection)
        VALUES (1, '/', NULL, NULL, NULL)
    """)

    conn.commit()
    return conn


def generate_placeholder_image(path: Path, width: int, height: int, color: str, label: str):
    """Generate a placeholder image with color and label."""
    path.parent.mkdir(parents=True, exist_ok=True)

    img = Image.new("RGB", (width, height), color)
    draw = ImageDraw.Draw(img)

    # Add label text
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
    except OSError:
        font = ImageFont.load_default()

    # Center the text
    bbox = draw.textbbox((0, 0), label, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    x = (width - text_width) // 2
    y = (height - text_height) // 2

    # Draw text with slight shadow for readability
    draw.text((x + 2, y + 2), label, fill="#00000088", font=font)
    draw.text((x, y), label, fill="#ffffff", font=font)

    img.save(path, "JPEG", quality=85)
    return img.size


def populate_data(conn: sqlite3.Connection):
    """Populate database with sample albums and images."""
    cur = conn.cursor()

    image_id = 0
    album_id = 1  # 1 is root

    for rel_path, title, num_photos in ALBUMS:
        album_id += 1

        # Create album directory
        album_dir = PHOTOS_DIR / rel_path.lstrip("/")
        album_dir.mkdir(parents=True, exist_ok=True)

        # Parse year from path for realistic dates
        year = int(rel_path.split("/")[1])
        album_date = datetime(year, random.randint(1, 12), random.randint(1, 28))

        # Insert album
        cur.execute("""
            INSERT INTO Albums (id, relativePath, date, caption, collection)
            VALUES (?, ?, ?, ?, ?)
        """, (album_id, rel_path, album_date.strftime("%Y-%m-%d"), title, None))

        # Generate photos for this album
        for i in range(num_photos):
            image_id += 1
            filename = f"IMG_{image_id:04d}.jpg"
            filepath = album_dir / filename

            # Random dimensions (landscape or portrait)
            if random.random() > 0.3:
                width, height = 800, 600  # Landscape
            else:
                width, height = 600, 800  # Portrait

            # Generate placeholder image
            color = random.choice(COLORS)
            label = f"{title[:20]}\n#{i+1}"
            generate_placeholder_image(filepath, width, height, color, label)

            # Photo date within a day or two of album date
            photo_date = album_date + timedelta(
                hours=random.randint(0, 48),
                minutes=random.randint(0, 59)
            )

            # Insert image record
            cur.execute("""
                INSERT INTO Images (id, album, name, status, category, modificationDate, fileSize)
                VALUES (?, ?, ?, 1, 1, ?, ?)
            """, (
                image_id,
                album_id,
                filename,
                photo_date.strftime("%Y-%m-%dT%H:%M:%S"),
                filepath.stat().st_size
            ))

            # Insert image information
            cur.execute("""
                INSERT INTO ImageInformation (imageid, creationDate, width, height, format)
                VALUES (?, ?, ?, ?, ?)
            """, (
                image_id,
                photo_date.strftime("%Y-%m-%dT%H:%M:%S"),
                width,
                height,
                "JPG"
            ))

            # Maybe add a caption (type=1 is user comment in DigiKam)
            caption = random.choice(CAPTIONS)
            if caption:
                cur.execute("""
                    INSERT INTO ImageComments (imageid, type, language, comment)
                    VALUES (?, 1, 'x-default', ?)
                """, (image_id, caption))

    conn.commit()
    print(f"Created {album_id - 1} albums with {image_id} total photos")


def main():
    print(f"Generating dev data in {DEV_DIR}")

    # Clean up existing
    if PHOTOS_DIR.exists():
        import shutil
        shutil.rmtree(PHOTOS_DIR)

    conn = create_database()
    populate_data(conn)
    conn.close()

    print(f"Database: {DB_PATH}")
    print(f"Photos: {PHOTOS_DIR}")
    print("Done!")


if __name__ == "__main__":
    main()
