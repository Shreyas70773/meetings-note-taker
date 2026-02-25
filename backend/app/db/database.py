"""
Database engine and session management.
"""

from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings

settings = get_settings()

# Resolve the database URL — ensure SQLite paths are absolute
_db_url = settings.database_url
if _db_url.startswith("sqlite") and ":///" in _db_url and not _db_url.startswith("sqlite+aiosqlite:////"):
    # Relative path like sqlite+aiosqlite:///./meeting_notes.db
    # Make it absolute relative to the backend directory
    _backend_dir = Path(__file__).resolve().parent.parent.parent
    _relative_part = _db_url.split("///", 1)[1]
    _abs_db_path = (_backend_dir / _relative_part).resolve()
    _db_url = f"sqlite+aiosqlite:///{_abs_db_path}"

# Build engine kwargs based on database type
_engine_kwargs: dict = {
    "echo": settings.app_debug,
}

if settings.database_url.startswith("sqlite"):
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    _engine_kwargs["pool_pre_ping"] = True

engine = create_async_engine(
    _db_url,
    **_engine_kwargs,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# Alias for use in background tasks (outside request lifecycle)
async_session_factory = AsyncSessionLocal


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""
    pass


async def get_db() -> AsyncSession:
    """Dependency: yields an async database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
