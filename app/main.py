"""SlimView - FastAPI application."""

import datetime
from pathlib import Path

import fastapi
import fastapi.responses
import fastapi.staticfiles
import fastapi.templating

from . import auth
from . import config
from . import digikam
from . import thumbnails

# Templates setup
templates = fastapi.templating.Jinja2Templates(
    directory=Path(__file__).parent / "templates"
)


def format_date(value: str | None) -> str:
    """Format date string as 'mmm. dd yyyy' (e.g., 'Jan. 15 2024')."""
    if not value:
        return ""
    try:
        # Handle ISO format dates (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS)
        date_str = value[:10]  # Take just the date part
        dt = datetime.datetime.strptime(date_str, "%Y-%m-%d")
        # Format as "Jan. 15 2024"
        return dt.strftime("%b. %d %Y")
    except (ValueError, TypeError):
        return value  # Return original if parsing fails


# Register custom Jinja2 filter
templates.env.filters["format_date"] = format_date

app = fastapi.FastAPI(title="SlimView", docs_url=None, redoc_url=None)

# Mount static files
app.mount("/static", fastapi.staticfiles.StaticFiles(directory="static"), name="static")


def error_response(
    request: fastapi.Request,
    code: int,
    title: str,
    message: str,
) -> fastapi.responses.HTMLResponse:
    """Render error page with given details."""
    context = {
        "request": request,
        "base_path": config.BASE_PATH,
        "gallery_title": config.GALLERY_TITLE,
        "user": auth.get_current_user(request),
        "code": code,
        "title": title,
        "message": message,
    }
    return templates.TemplateResponse("error.html", context, status_code=code)


@app.exception_handler(404)
async def not_found_handler(
    request: fastapi.Request, exc: fastapi.HTTPException
) -> fastapi.responses.HTMLResponse:
    """Handle 404 Not Found errors."""
    return error_response(
        request,
        404,
        "Not Found",
        "The page you're looking for doesn't exist.",
    )


@app.exception_handler(401)
async def unauthorized_handler(
    request: fastapi.Request, exc: fastapi.HTTPException
) -> fastapi.responses.Response:
    """Handle 401 Unauthorized errors."""
    # Redirect to login for HTML requests
    accept = request.headers.get("accept", "")
    if "text/html" in accept:
        return fastapi.responses.RedirectResponse(
            url=f"{config.BASE_PATH}/login",
            status_code=303,
        )
    return error_response(request, 401, "Unauthorized", "Authentication required.")


@app.exception_handler(500)
async def server_error_handler(
    request: fastapi.Request, exc: Exception
) -> fastapi.responses.HTMLResponse:
    """Handle 500 Internal Server errors."""
    return error_response(
        request,
        500,
        "Server Error",
        "Something went wrong. Please try again later.",
    )


def template_context(request: fastapi.Request, **kwargs) -> dict:
    """Build template context with common variables."""
    return {
        "request": request,
        "base_path": config.BASE_PATH,
        "gallery_title": config.GALLERY_TITLE,
        "user": auth.get_current_user(request),
        **kwargs,
    }


@app.get("/", response_class=fastapi.responses.RedirectResponse)
async def index():
    """Redirect to albums list."""
    return fastapi.responses.RedirectResponse(
        url=f"{config.BASE_PATH}/albums",
        status_code=302,
    )


@app.get("/login", response_class=fastapi.responses.HTMLResponse)
async def login_page(request: fastapi.Request, error: str | None = None):
    """Show login form."""
    # If already authenticated, redirect to albums
    if auth.get_current_user(request):
        return fastapi.responses.RedirectResponse(
            url=f"{config.BASE_PATH}/albums",
            status_code=302,
        )
    return templates.TemplateResponse(
        "login.html",
        template_context(request, error=error),
    )


@app.post("/login", response_class=fastapi.responses.RedirectResponse)
async def login_submit(request: fastapi.Request, token: str = fastapi.Form(...)):
    """Process login form submission."""
    user = auth.validate_token(token)
    if not user:
        return templates.TemplateResponse(
            "login.html",
            template_context(request, error="Invalid access token"),
            status_code=401,
        )

    # Create redirect response with signed cookie
    response = fastapi.responses.RedirectResponse(
        url=f"{config.BASE_PATH}/albums",
        status_code=303,
    )
    response.set_cookie(
        key=auth.COOKIE_NAME,
        value=auth.create_signed_cookie(token),
        max_age=auth.COOKIE_MAX_AGE,
        httponly=True,
        samesite="lax",
    )
    return response


@app.post("/logout", response_class=fastapi.responses.RedirectResponse)
async def logout():
    """Clear authentication cookie and redirect to login."""
    response = fastapi.responses.RedirectResponse(
        url=f"{config.BASE_PATH}/login",
        status_code=303,
    )
    response.delete_cookie(key=auth.COOKIE_NAME)
    return response


@app.get("/albums", response_class=fastapi.responses.HTMLResponse)
async def albums_list(request: fastapi.Request, _user: auth.AuthDep):
    """List top-level albums."""
    albums = digikam.get_albums()  # Returns only top-level albums
    return templates.TemplateResponse(
        "albums.html",
        template_context(request, albums=albums, breadcrumbs=[]),
    )


@app.get("/albums/{album_id}", response_class=fastapi.responses.HTMLResponse)
async def album_detail(request: fastapi.Request, album_id: int, _user: auth.AuthDep):
    """Show album contents (photos and/or child albums)."""
    album = digikam.get_album(album_id)
    if not album:
        raise fastapi.HTTPException(status_code=404, detail="Album not found")

    photos = digikam.get_photos(album_id)
    child_albums = digikam.get_albums(parent_path=album.path)
    breadcrumbs = digikam.get_breadcrumbs(album.path)

    return templates.TemplateResponse(
        "album.html",
        template_context(
            request,
            album=album,
            photos=photos,
            child_albums=child_albums,
            breadcrumbs=breadcrumbs,
        ),
    )


@app.get("/photo/{photo_id}")
async def photo_full(photo_id: int, _user: auth.AuthDep):
    """Serve full-size photo."""
    path = digikam.get_photo_path(photo_id)
    if not path or not path.exists():
        raise fastapi.HTTPException(status_code=404, detail="Photo not found")
    return fastapi.responses.FileResponse(
        path,
        media_type="image/jpeg",
    )


@app.get("/thumb/{photo_id}")
async def photo_thumb(photo_id: int, _user: auth.AuthDep):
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
