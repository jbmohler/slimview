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
  -e SLIMVIEW_SECRET_KEY=your-secret-key \
  -e SLIMVIEW_TOKENS_FILE=/config/tokens.json \
  slimview:latest
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed technical documentation.
