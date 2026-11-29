from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings, get_settings


def _ensure_sqlite_dir(database_url: str) -> None:
    if database_url.startswith("sqlite"):
        # Extract path after ///
        parts = database_url.split("///", 1)
        if len(parts) == 2 and parts[1] != ":memory:":
            db_path = Path(parts[1])
            db_path.parent.mkdir(parents=True, exist_ok=True)


def build_engine(settings: Settings | None = None) -> AsyncEngine:
    cfg = settings or get_settings()
    _ensure_sqlite_dir(cfg.database_url)
    kwargs: dict[str, object] = {"echo": False, "future": True}
    if cfg.database_url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    engine = create_async_engine(cfg.database_url, **kwargs)
    if cfg.database_url.startswith("sqlite"):
        @event.listens_for(engine.sync_engine, "connect")
        def _set_sqlite_pragma(dbapi_conn: object, _conn_record: object) -> None:
            cursor = dbapi_conn.cursor()  # type: ignore[attr-defined]
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    return engine


engine = build_engine()
AsyncSessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)


async def get_db_session() -> AsyncIterator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        yield session
