# Claude Build Guide

Instructions for Claude (AI assistant) when building and modifying SlimView.

## Project Context

This is a read-only photo gallery that reads directly from a DigiKam SQLite database. The target audience is a small group of family members accessing ~15,000 photos over 20 years. Performance matters but extreme optimization does not.

## Core Principles

1. **Keep it simple** - This is a focused tool, not a framework
2. **No build steps** - Plain CSS, Alpine.js via CDN, no webpack/vite
3. **Read-only** - Never write to the DigiKam database or photo files
4. **Fail gracefully** - Missing thumbnails, broken images, DB issues should not crash the app

## Tech Stack Decisions (Do Not Change)

- **Backend**: Python 3.11+, FastAPI, Jinja2
- **Frontend**: Alpine.js (CDN), custom CSS (no Tailwind)
- **Images**: Pillow for thumbnails
- **Database**: sqlite3 stdlib for DigiKam, no ORM

## Implementation Guidelines

### Python Style

**Linting**: Run `ruff check` before committing. Config is in `ruff.toml`.

**Import style**: Always use module imports, not `from` imports:

```python
# Good - module is explicit at call site
import fastapi
import fastapi.responses

app = fastapi.FastAPI()

@app.get("/", response_class=fastapi.responses.HTMLResponse)
async def index():
    ...

# Bad - unclear where names come from
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI()
```

Exception: relative imports within the app package are fine:
```python
from . import config  # OK - it's our own module
```

**General style**:
```python
# Use async where it matters (IO), sync is fine for CPU work
# Prefer simple functions over classes unless state is needed
# Type hints on function signatures, not internal variables

async def get_album(album_id: int) -> Album | None:
    ...
```

**Dependencies to use:**
- `fastapi` - web framework
- `uvicorn` - ASGI server
- `jinja2` - templating
- `pillow` - image processing
- `python-multipart` - form handling
- `itsdangerous` - cookie signing

**Do not add:**
- SQLAlchemy or any ORM
- Pydantic settings (use simple config.py)
- Background task queues
- Caching libraries (filesystem caching is sufficient)

### DigiKam Database

The database is `digikam4.db` (SQLite). Connect read-only:

```python
sqlite3.connect(f"file:{path}?mode=ro", uri=True)
```

**Key queries:**

```sql
-- Albums with photo counts
SELECT a.id, a.relativePath, COUNT(i.id) as photo_count
FROM Albums a
LEFT JOIN Images i ON i.album = a.id
WHERE a.relativePath != '/'
GROUP BY a.id
ORDER BY a.relativePath;

-- Photos in album with metadata
SELECT i.id, i.name, info.creationDate, c.comment
FROM Images i
LEFT JOIN ImageInformation info ON info.imageid = i.id
LEFT JOIN ImageComments c ON c.imageid = i.id AND c.type = 1
WHERE i.album = ?
ORDER BY info.creationDate;

-- Album path for serving photos
SELECT a.relativePath FROM Albums a WHERE a.id = ?;
```

**DigiKam paths:**
- `Albums.relativePath` is relative to the collection root (e.g., `/2023/Christmas`)
- Full photo path: `{PHOTOS_ROOT}{album.relativePath}/{image.name}`

**Nested albums:**
DigiKam supports hierarchical album structures via path hierarchy (e.g., `/2023`, `/2023/Summer`, `/2023/Summer/Beach`). Support browsing nested albums by parsing the path structure. The `Albums` table has a `parentAlbum` field that can be used for hierarchy, but path-based parsing is simpler.

### Thumbnails

Generate on first request, cache forever (photos don't change):

```python
thumb_path = cache_dir / "thumbs" / str(album_id) / f"{image_id}.jpg"

if not thumb_path.exists():
    generate_thumbnail(source_path, thumb_path, size=(300, 300))

return FileResponse(thumb_path)
```

**Thumbnail generation:**
- Handle EXIF orientation (use `ImageOps.exif_transpose`)
- Fit within 300x300, maintain aspect ratio
- JPEG quality 80
- Create parent directories as needed

### Authentication

Simple token-based auth:

```python
# Middleware checks for valid token
# Token in cookie "slimview_token" or query param "token"
# If invalid/missing, redirect to /login (for pages) or 401 (for assets)
```

**Token storage (JSON file):**
```json
{
  "tokens": {
    "a1b2c3d4...": {"name": "Alice", "created": "2024-01-15"}
  }
}
```

Load tokens at startup, no hot-reload needed (restart container to add tokens).

### Configuration File

App settings are stored in a JSON config file (default: `/config/slimview.json`):

```json
{
  "gallery_title": "Family Photos",
  "tokens": {
    "a1b2c3d4...": {"name": "Alice", "created": "2024-01-15"}
  }
}
```

- `gallery_title`: Displayed in the header; defaults to "Photos" if not set
- `tokens`: Authentication tokens (can also be in separate tokens.json for backwards compatibility)

### Jinja2 Templates

**Base template provides:**
- HTML5 doctype, viewport meta
- Alpine.js script (CDN)
- CSS includes (reset.css, main.css)
- Base path variable for URLs
- Header with configurable gallery title (from JSON config)
- Fixed footer with SlimView branding

**Date formatting:**
Display dates in "mmm. dd yyyy" format (e.g., "Jan. 15 2024"), not ISO format. Use a Jinja2 filter or format dates in Python before passing to templates.

**URL generation:**
Always use the `url_for` helper or prepend `{{ base_path }}`:

```html
<a href="{{ base_path }}/albums/{{ album.id }}">
<img src="{{ base_path }}/thumb/{{ photo.id }}">
```

### Alpine.js Patterns

Keep Alpine usage minimal and localized:

```html
<!-- Lightbox state -->
<div x-data="{ current: null }">
  <img @click="current = photo" ...>

  <div x-show="current" x-cloak @keydown.escape.window="current = null">
    ...
  </div>
</div>
```

**Use Alpine for:**
- Lightbox open/close
- Keyboard navigation
- Lazy loading with `x-intersect`

**Do not use Alpine for:**
- Fetching data (server renders everything)
- Complex state management
- Animation (use CSS transitions)

### CSS Guidelines

**reset.css** - already defined, provides:
- `box-sizing: border-box` on all elements
- Zero margins/padding
- Block images, `max-width: 100%`
- Inherited fonts on form elements

**main.css** - use semantic class names:

```css
/* Good - describes purpose */
.album-grid { }
.photo-card { }
.photo-card-caption { }
.lightbox { }
.lightbox-image { }

/* Bad - describes appearance */
.grid-4-col { }
.mt-20 { }
.text-center { }
```

**CSS custom properties for theming:**
```css
:root {
  --color-bg: #1a1a1a;
  --color-text: #e0e0e0;
  --color-accent: #4a9eff;
  --spacing-unit: 0.5rem;
  --thumb-size: 200px;
}
```

**Responsive approach:**
- Mobile-first
- Use CSS Grid for photo layouts
- Breakpoints: 640px (sm), 1024px (lg)

### Error Handling

```python
# Missing photo/thumbnail - return placeholder or 404, don't crash
# DB connection error - show error page, log details
# Invalid album ID - 404 page
# Auth failure - redirect to login, don't expose details
```

### File Organization

When creating new files:
- Routes go in `main.py` (single file is fine for this scope)
- Split to modules only if a file exceeds ~300 lines
- Templates: one file per page, components in `components/` subfolder
- Static files: `css/` and `js/` subdirectories

## Development Setup

```bash
# Create venv and install dev tools
python3 -m venv venv
./venv/bin/pip install -r requirements-dev.txt

# Run linter
./venv/bin/ruff check .

# Run tests
python3 test_server.py
```

## Testing Approach

Minimal testing, focused on:
- DigiKam query parsing (unit tests)
- Auth middleware (unit tests)
- Thumbnail generation (manual verification)

No end-to-end tests needed for initial version.

## Common Tasks

### Adding a new route

1. Add route function in `main.py`
2. Create template in `templates/`
3. Add any new CSS classes to `main.css`

### Adding a new config option

1. Add to `config.py` with environment variable
2. Document in ARCHITECTURE.md configuration table
3. Add to Dockerfile ENV if needed

### Debugging DigiKam queries

```python
# Temporarily in digikam.py
import logging
logging.basicConfig(level=logging.DEBUG)
# Log queries before execution
```

## Do Not

- Add JavaScript build tooling (webpack, vite, esbuild)
- Add CSS frameworks or preprocessors
- Add database migration tools
- Add user registration or OAuth
- Optimize prematurely (lazy load, CDN, etc. can come later)
- Add features not in ARCHITECTURE.md without asking

## When Uncertain

If a decision isn't covered here:
1. Prefer the simpler approach
2. Match existing patterns in the codebase
3. Ask the user before adding complexity
