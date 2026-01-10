"""SlimView - FastAPI application."""

import fastapi
import fastapi.responses
import fastapi.staticfiles

from . import config

app = fastapi.FastAPI(title="SlimView", docs_url=None, redoc_url=None)

# Mount static files
app.mount("/static", fastapi.staticfiles.StaticFiles(directory="static"), name="static")


@app.get("/", response_class=fastapi.responses.HTMLResponse)
async def index():
    """Landing page - will redirect to albums or login."""
    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>SlimView</title>
</head>
<body>
    <h1>SlimView</h1>
    <p>Photo gallery is running.</p>
    <p>Base path: {config.BASE_PATH or '(none)'}</p>
</body>
</html>
"""


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/debug/config")
async def debug_config():
    """Debug endpoint - shows non-secret config. Remove in production."""
    return {
        "base_path": config.BASE_PATH,
        "photos_root": config.PHOTOS_ROOT,
        "digikam_db": config.DIGIKAM_DB,
        "cache_dir": config.CACHE_DIR,
    }
