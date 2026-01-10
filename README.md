# SlimView

A lightweight, read-only photo gallery for exposing a DigiKam collection to authenticated viewers over the web.

## Project Goals

- **DigiKam Integration**: Read directly from DigiKam's SQLite database - no import/sync step required
- **Folder Albums**: Display photos organized by DigiKam's album (folder) structure
- **Metadata Display**: Show photo dates and captions from DigiKam
- **Fast Browsing**: Thumbnail caching, lazy loading, responsive up to 250 photos per album
- **Simple Auth**: Token-based access for a small set of known viewers
- **Read-Only**: No editing, uploading, or modification of the photo collection
- **Easy Deployment**: Single Docker container behind a reverse proxy

## Non-Goals

- Photo editing or uploads
- User self-registration
- Social features (comments, likes)
- Full-text search or AI tagging
- Mobile apps

## Technical Summary

| Component | Choice |
|-----------|--------|
| Backend | Python / FastAPI |
| Templating | Jinja2 |
| Frontend | Alpine.js (no build step) |
| Styling | Custom CSS (reset + bespoke classes) |
| Database | DigiKam SQLite (read-only) + app SQLite for tokens |
| Thumbnails | Generated on demand, cached to disk |
| Auth | Bearer tokens, distributed out-of-band |
| Deployment | Docker, single port, reverse-proxy ready |

## Quick Start

```bash
docker run -d \
  -p 8080:8080 \
  -v /path/to/photos:/photos:ro \
  -v /path/to/digikam.db:/data/digikam4.db:ro \
  -v /path/to/cache:/cache \
  -v /path/to/config:/config:ro \
  -e SLIMVIEW_SECRET_KEY=your-secret-key \
  slimview:latest
```

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `SLIMVIEW_SECRET_KEY` | `change-me-in-production` | Secret key for signing cookies |
| `SLIMVIEW_DIGIKAM_DB` | `/data/digikam4.db` | Path to DigiKam database |
| `SLIMVIEW_PHOTOS_ROOT` | `/photos` | Root directory for photos |
| `SLIMVIEW_CACHE_DIR` | `/cache` | Directory for thumbnail cache |
| `SLIMVIEW_TOKENS_FILE` | `/config/tokens.json` | Path to tokens file |
| `SLIMVIEW_CONFIG_FILE` | `/config/slimview.json` | Path to config file |
| `SLIMVIEW_BASE_PATH` | `` | URL prefix (for reverse proxy) |

### Config File (slimview.json)

```json
{
  "gallery_title": "Family Photos",
  "tokens": {
    "your-token-here": {"name": "Alice", "created": "2024-01-15"}
  }
}
```

- `gallery_title`: Displayed in the header (default: "Photos")
- `tokens`: Authentication tokens (can also be in separate tokens.json)

### Token Management

Tokens can be stored in either:
1. The main config file (`slimview.json`) under the `tokens` key
2. A separate tokens file (`tokens.json`)

If both exist, tokens from both files are merged, with the separate tokens file taking precedence.

To generate a secure token:
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## Development

### Setup

```bash
# Create virtual environment
python3 -m venv venv
./venv/bin/pip install -r requirements-dev.txt

# Run linter
./venv/bin/ruff check .

# Run tests
./venv/bin/python -m pytest tests/ -v
```

### Running with Docker Compose

```bash
docker compose up --build
```

This uses the `dev/` directory for test data:
- `dev/photos/` - Sample photo library
- `dev/digikam4.db` - DigiKam database
- `dev/tokens.json` - Test tokens (use `dev-token-12345`)
- `dev/slimview.json` - Gallery configuration

Access at http://localhost:8080 and log in with `dev-token-12345`.

## Production Deployment

### Behind a Reverse Proxy

When running behind a reverse proxy (nginx, Caddy, etc.) with a URL prefix:

```bash
docker run -d \
  -e SLIMVIEW_BASE_PATH=/gallery \
  ...
```

Example nginx configuration:
```nginx
location /gallery/ {
    proxy_pass http://slimview:8080/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}
```

### HTTPS

SlimView does not handle HTTPS directly. Use a reverse proxy with Let's Encrypt or similar for HTTPS termination.

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed technical documentation.
