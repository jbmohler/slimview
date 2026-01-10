"""Authentication module for token-based auth."""

import json
import pathlib
import typing

import fastapi
import fastapi.responses
import itsdangerous

from . import config

# Cookie settings
COOKIE_NAME = "slimview_token"
COOKIE_MAX_AGE = 60 * 60 * 24 * 30  # 30 days


def _load_tokens() -> dict[str, dict]:
    """Load tokens from JSON config files.

    Tokens can be in:
    1. The main config file (slimview.json) under "tokens" key
    2. A separate tokens file (tokens.json)

    Both sources are merged, with tokens.json taking precedence.
    """
    tokens = {}

    # Load from main config file
    config_path = pathlib.Path(config.CONFIG_FILE)
    if config_path.exists():
        try:
            data = json.loads(config_path.read_text())
            if isinstance(data.get("tokens"), dict):
                tokens.update(data["tokens"])
        except (json.JSONDecodeError, OSError):
            pass

    # Load from separate tokens file (takes precedence)
    tokens_path = pathlib.Path(config.TOKENS_FILE)
    if tokens_path.exists():
        try:
            data = json.loads(tokens_path.read_text())
            if isinstance(data.get("tokens"), dict):
                tokens.update(data["tokens"])
            elif isinstance(data, dict) and not data.get("tokens"):
                # Support flat format: {"token1": {...}, "token2": {...}}
                for key, value in data.items():
                    if isinstance(value, dict):
                        tokens[key] = value
        except (json.JSONDecodeError, OSError):
            pass

    return tokens


# Load tokens at startup
_tokens = _load_tokens()


def get_signer() -> itsdangerous.URLSafeTimedSerializer:
    """Get URL-safe timed serializer for signing cookies."""
    return itsdangerous.URLSafeTimedSerializer(config.SECRET_KEY)


def validate_token(token: str | None) -> dict | None:
    """Validate a token and return user info or None."""
    if not token:
        return None
    return _tokens.get(token)


def create_signed_cookie(token: str) -> str:
    """Create a signed cookie value from a token."""
    return get_signer().dumps(token)


def read_signed_cookie(cookie_value: str) -> str | None:
    """Read and validate a signed cookie, returning the token or None."""
    try:
        return get_signer().loads(cookie_value, max_age=COOKIE_MAX_AGE)
    except (itsdangerous.BadSignature, itsdangerous.SignatureExpired):
        return None


def get_token_from_request(request: fastapi.Request) -> str | None:
    """Extract token from request (cookie or query param)."""
    # Try cookie first
    cookie_value = request.cookies.get(COOKIE_NAME)
    if cookie_value:
        token = read_signed_cookie(cookie_value)
        if token:
            return token

    # Try query param
    token = request.query_params.get("token")
    if token:
        return token

    return None


def get_current_user(request: fastapi.Request) -> dict | None:
    """Get current user info from request, or None if not authenticated."""
    token = get_token_from_request(request)
    if not token:
        return None
    return validate_token(token)


async def require_auth(request: fastapi.Request) -> dict:
    """FastAPI dependency that requires authentication.

    For HTML pages, redirects to login.
    For API/asset requests, returns 401.
    """
    user = get_current_user(request)
    if user:
        return user

    # Check if this is an API/asset request or HTML page
    accept = request.headers.get("accept", "")
    if "text/html" in accept:
        # Redirect to login for HTML pages
        login_url = f"{config.BASE_PATH}/login"
        raise fastapi.HTTPException(
            status_code=303,
            headers={"Location": login_url},
        )

    # Return 401 for API/assets
    raise fastapi.HTTPException(status_code=401, detail="Authentication required")


# Dependency for optional auth (doesn't require login)
def get_optional_user(
    request: fastapi.Request,
) -> dict | None:
    """FastAPI dependency for optional authentication."""
    return get_current_user(request)


# Type alias for the auth dependency
AuthDep = typing.Annotated[dict, fastapi.Depends(require_auth)]
OptionalAuthDep = typing.Annotated[dict | None, fastapi.Depends(get_optional_user)]
