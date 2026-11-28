from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
from pathlib import Path

from app.core.config import Settings
from app.core.exceptions import AuthorizationError, ValidationError

ALLOWED_MIME_TYPES: dict[str, str] = {
    "application/pdf": "pdf",
    "image/jpeg": "image",
    "image/jpg": "image",
    "image/png": "image",
    "text/plain": "text",
}

ALLOWED_EXTENSIONS: dict[str, str] = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".txt": "text/plain",
}

DEMO_USER_ID = "demo-user-001"
SAFE_USER_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{3,64}$")
SAFE_FILENAME_RE = re.compile(r"[^a-zA-Z0-9._-]")


def sanitize_filename(filename: str) -> str:
    base = Path(filename).name.strip() or "document"
    cleaned = SAFE_FILENAME_RE.sub("_", base)
    return cleaned[:120]


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sniff_mime_type(data: bytes, declared_mime: str | None, filename: str) -> str:
    """Validate file integrity using magic bytes rather than trusting extension alone."""
    ext = Path(filename).suffix.lower()
    if data.startswith(b"%PDF-"):
        return "application/pdf"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    # Plain UTF-8 text check (no NUL bytes, decodable as UTF-8)
    if b"\x00" not in data[:4096]:
        try:
            data[:8192].decode("utf-8")
            if declared_mime == "text/plain" or ext == ".txt":
                return "text/plain"
        except UnicodeDecodeError:
            pass
    raise ValidationError(
        "Unsupported or corrupted file. Allowed formats: PDF, JPG, PNG, and plain text.",
        detail={"declared_mime": declared_mime, "extension": ext},
    )


def validate_upload_bytes(
    data: bytes,
    filename: str,
    declared_mime: str | None,
    max_bytes: int,
) -> tuple[str, str]:
    """Validate upload size, integrity, and MIME type. Returns (mime_type, sha256)."""
    if not data:
        raise ValidationError("Uploaded file is empty.")
    if len(data) > max_bytes:
        raise ValidationError(
            f"File exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
            detail={"size_bytes": len(data), "max_bytes": max_bytes},
        )
    actual_mime = sniff_mime_type(data, declared_mime, filename)
    if actual_mime not in ALLOWED_MIME_TYPES:
        raise ValidationError(
            "Unsupported file type.",
            detail={"detected_mime": actual_mime},
        )
    return actual_mime, compute_sha256(data)


def sign_user_token(user_id: str, secret: str) -> str:
    """Create a compact HMAC-signed bearer token for auth-ready user isolation."""
    payload = base64.urlsafe_b64encode(json.dumps({"sub": user_id}).encode("utf-8")).decode("ascii")
    sig = hmac.new(secret.encode("utf-8"), payload.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def verify_user_token(token: str, secret: str) -> str:
    """Verify HMAC-signed bearer token and extract user_id."""
    try:
        payload_b64, sig = token.split(".", 1)
    except ValueError as exc:
        raise AuthorizationError("Malformed authorization token.") from exc
    expected = hmac.new(secret.encode("utf-8"), payload_b64.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        raise AuthorizationError("Invalid authorization token signature.")
    try:
        data = json.loads(base64.urlsafe_b64decode(payload_b64.encode("ascii")).decode("utf-8"))
        sub = str(data["sub"])
    except Exception as exc:
        raise AuthorizationError("Invalid authorization token payload.") from exc
    if not SAFE_USER_ID_RE.match(sub):
        raise AuthorizationError("Invalid user identifier in token.")
    return sub


def extract_user_id(
    authorization: str | None,
    x_user_id: str | None,
    settings: Settings,
) -> str:
    """Resolve authenticated user ID according to configured auth mode."""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
        return verify_user_token(token, settings.awaaz_secret_key)

    if settings.awaaz_auth_mode == "strict_token":
        raise AuthorizationError("Bearer token is required.")

    if x_user_id:
        cleaned = x_user_id.strip()
        if not SAFE_USER_ID_RE.match(cleaned):
            raise ValidationError("Invalid X-User-Id header format.")
        return cleaned

    return DEMO_USER_ID
