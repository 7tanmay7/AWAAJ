from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from app.core.config import Settings
from app.core.exceptions import AuthorizationError
from app.core.security import sanitize_filename


class LocalDocumentStorage:
    """Isolated per-user local file storage with path-traversal guards."""

    def __init__(self, settings: Settings) -> None:
        self.root = settings.storage_path.resolve()

    def save_bytes(self, user_id: str, filename: str, data: bytes) -> str:
        safe_name = sanitize_filename(filename)
        user_dir = (self.root / user_id).resolve()
        if not str(user_dir).startswith(str(self.root)):
            raise AuthorizationError("Invalid storage path.")
        user_dir.mkdir(parents=True, exist_ok=True)
        dest = (user_dir / f"{uuid4().hex}_{safe_name}").resolve()
        if not str(dest).startswith(str(user_dir)):
            raise AuthorizationError("Invalid storage destination.")
        dest.write_bytes(data)
        return str(dest)

    def read_bytes(self, storage_path: str, user_id: str) -> bytes:
        target = Path(storage_path).resolve()
        expected_dir = (self.root / user_id).resolve()
        if not str(target).startswith(str(expected_dir)):
            raise AuthorizationError("Cross-user file access denied.")
        return target.read_bytes()

    def delete_file(self, storage_path: str, user_id: str) -> None:
        target = Path(storage_path).resolve()
        expected_dir = (self.root / user_id).resolve()
        if str(target).startswith(str(expected_dir)) and target.exists():
            target.unlink()
