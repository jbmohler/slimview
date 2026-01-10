"""SlimView - FastAPI application."""

from pathlib import Path

import fastapi
import fastapi.responses
import fastapi.staticfiles
import fastapi.templating

from . import config
from . import digikam
from . import thumbnails

# Templates setup
templates = fastapi.templating.Jinja2Templates(
    directory=Path(__file__).parent / "templates"
)

app = fastapi.FastAPI(title="SlimView", docs_url=None, redoc_url=None)

# Mount static files
app.mount("/static", fastapi.staticfiles.StaticFiles(directory="static"), name="static")


def template_context(request: fastapi.Request, **kwargs) -> dict:
    """Build template context with common variables."""
    return {
        "request": request,
        "base_path": config.BASE_PATH,
        **kwargs,
    }


@app.get("/", response_class=fastapi.responses.RedirectResponse)
async def index():
    """Redirect to albums list."""
    return fastapi.responses.RedirectResponse(
        url=f"{config.BASE_PATH}/albums",
        status_code=302,
    )


@app.get("/albums", response_class=fastapi.responses.HTMLResponse)
async def albums_list(request: fastapi.Request):
    """List all albums."""
    albums = digikam.get_albums()
    return templates.TemplateResponse(
        "albums.html",
        template_context(request, albums=albums),
    )


@app.get("/albums/{album_id}", response_class=fastapi.responses.HTMLResponse)
async def album_detail(request: fastapi.Request, album_id: int):
    """Show photos in an album."""
    album = digikam.get_album(album_id)
    if not album:
        raise fastapi.HTTPException(status_code=404, detail="Album not found")
    photos = digikam.get_photos(album_id)
    return templates.TemplateResponse(
        "album.html",
        template_context(request, album=album, photos=photos),
    )


@app.get("/photo/{photo_id}")
async def photo_full(photo_id: int):
    """Serve full-size photo."""
    path = digikam.get_photo_path(photo_id)
    if not path or not path.exists():
        raise fastapi.HTTPException(status_code=404, detail="Photo not found")
    return fastapi.responses.FileResponse(
        path,
        media_type="image/jpeg",
    )


@app.get("/thumb/{photo_id}")
async def photo_thumb(photo_id: int):
    """Serve thumbnail, generating if needed."""
    photo = digikam.get_photo(photo_id)
    if not photo:
        raise fastapi.HTTPException(status_code=404, detail="Photo not found")

    source_path = digikam.get_photo_path(photo_id)
    if not source_path or not source_path.exists():
        raise fastapi.HTTPException(status_code=404, detail="Photo file not found")

    thumb_path = thumbnails.get_or_create_thumbnail(
        photo_id, photo.album_id, source_path
    )

    if not thumb_path:
        # Fall back to full-size if thumbnail generation failed
        return fastapi.responses.FileResponse(source_path, media_type="image/jpeg")

    return fastapi.responses.FileResponse(thumb_path, media_type="image/jpeg")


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
