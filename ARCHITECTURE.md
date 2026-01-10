# Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        Docker Container                         │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │                    FastAPI Application                     │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐   │  │
│  │  │   Routes    │  │  DigiKam    │  │   Thumbnail     │   │  │
│  │  │  (Jinja2)   │  │   Reader    │  │   Generator     │   │  │
│  │  └─────────────┘  └─────────────┘  └─────────────────┘   │  │
│  │  ┌─────────────┐  ┌─────────────┐                        │  │
│  │  │    Auth     │  │   Static    │                        │  │
│  │  │ Middleware  │  │   Files     │                        │  │
│  │  └─────────────┘  └─────────────┘                        │  │
│  └───────────────────────────────────────────────────────────┘  │
│                              │                                   │
│              ┌───────────────┼───────────────┐                  │
│              ▼               ▼               ▼                  │
│     ┌─────────────┐  ┌─────────────┐  ┌─────────────┐          │
│     │   /photos   │  │ /digikam.db │  │   /cache    │          │
│     │  (ro mount) │  │  (ro mount) │  │  (rw mount) │          │
│     └─────────────┘  └─────────────┘  └─────────────┘          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼ :8080
                    ┌─────────────────┐
                    │  Reverse Proxy  │
                    │ (nginx/traefik) │
                    └─────────────────┘
```

## Directory Structure

```
slimview/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app, routes
│   ├── config.py            # Settings from environment
│   ├── auth.py              # Token validation middleware
│   ├── digikam.py           # DigiKam database reader
│   ├── thumbnails.py        # Thumbnail generation/caching
│   └── templates/
│       ├── base.html        # Layout with Alpine.js
│       ├── login.html       # Token entry
│       ├── albums.html      # Album listing
│       ├── album.html       # Photo grid
│       └── components/
│           ├── photo_grid.html
│           └── lightbox.html
├── static/
│   ├── css/
│   │   ├── reset.css        # Margin reset, box-sizing
│   │   └── main.css         # Application styles
│   └── js/
│       └── app.js           # Minimal Alpine components
├── Dockerfile
├── requirements.txt
├── README.md
├── ARCHITECTURE.md
└── CLAUDE.md
```

## Components

### DigiKam Reader (`digikam.py`)

Reads from DigiKam's SQLite database (read-only connection).

**Key tables:**
- `Albums` - folder structure, `relativePath`, `id`
- `Images` - photo files, links to album via `album` foreign key
- `ImageComments` - captions (type=1 for user comments)
- `ImageInformation` - dates, rating

**Queries needed:**
- List all albums (folders) with photo counts
- List photos in an album with metadata
- Get single photo details

### Thumbnail Generator (`thumbnails.py`)

- Generates thumbnails on first request
- Stores in `/cache/thumbs/{album_id}/{image_id}.jpg`
- Standard size: 300x300, quality 80
- Uses Pillow with EXIF orientation handling

### Auth Middleware (`auth.py`)

- Tokens stored in JSON file or SQLite table
- Token passed via cookie (set after login) or query param (for sharing)
- Middleware validates on all routes except `/login` and `/static`
- Tokens are random strings, no expiry initially (add later if needed)

**Token file format (JSON):**
```json
{
  "tokens": {
    "abc123...": {"name": "Mom", "created": "2024-01-15"},
    "def456...": {"name": "Siblings", "created": "2024-01-15"}
  }
}
```

### Routes

| Route | Method | Description |
|-------|--------|-------------|
| `/` | GET | Redirect to albums or login |
| `/login` | GET | Token entry form |
| `/login` | POST | Validate token, set cookie |
| `/logout` | POST | Clear cookie |
| `/albums` | GET | List all albums |
| `/albums/{id}` | GET | Photo grid for album |
| `/photo/{id}` | GET | Full-size photo (original) |
| `/thumb/{id}` | GET | Thumbnail (cached) |

### Frontend

**Alpine.js responsibilities:**
- Lightbox open/close state
- Keyboard navigation (arrow keys, escape)
- Lazy loading intersection observer
- Any future filtering/sorting UI

**CSS structure:**
- `reset.css` - normalize margins, box-sizing, image defaults
- `main.css` - semantic classes: `.album-grid`, `.photo-card`, `.lightbox`, etc.

## Configuration

All configuration via environment variables:

| Variable | Required | Description |
|----------|----------|-------------|
| `SLIMVIEW_SECRET_KEY` | Yes | Secret for cookie signing |
| `SLIMVIEW_DIGIKAM_DB` | No | Path to digikam4.db (default: `/data/digikam4.db`) |
| `SLIMVIEW_PHOTOS_ROOT` | No | Path to photos (default: `/photos`) |
| `SLIMVIEW_CACHE_DIR` | No | Path for thumbnails (default: `/cache`) |
| `SLIMVIEW_TOKENS_FILE` | No | Path to tokens JSON (default: `/config/tokens.json`) |
| `SLIMVIEW_BASE_PATH` | No | URL base path if behind sub-path proxy (default: `""`) |

## Docker Mounts

| Container Path | Host Path | Mode | Purpose |
|----------------|-----------|------|---------|
| `/photos` | Photo collection root | ro | Original photos |
| `/data/digikam4.db` | DigiKam database file | ro | Metadata source |
| `/cache` | Persistent cache dir | rw | Thumbnail storage |
| `/config` | Config directory | ro | tokens.json |

## Reverse Proxy Notes

The app should work behind a sub-path (e.g., `/photos/`). The `SLIMVIEW_BASE_PATH` variable ensures:
- All generated URLs include the prefix
- Static assets load correctly
- Redirects go to the right place

Example nginx:
```nginx
location /photos/ {
    proxy_pass http://slimview:8080/;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

## Future Considerations (Not in Initial Scope)

- Token expiry and refresh
- Admin UI for token management
- Album permissions (restrict tokens to specific albums)
- Search by date range
- EXIF display panel
- Slideshow mode
