"""Database connection setup (SQLAlchemy with SQLite or PostgreSQL)."""
import os

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import NullPool

from app.config import settings


def normalize_database_url(url: str) -> str:
    """Convert legacy 'postgres://' URLs to 'postgresql://' for SQLAlchemy 2.0."""
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql://", 1)
    return url


def resolve_database_url(configured_url: str) -> str:
    """Resolve database URL with POSTGRES_URL fallback and fail fast if SQLite on Vercel."""
    raw_url = configured_url
    if not os.getenv("DATABASE_URL") and raw_url == "sqlite:///./aicte_portal.db":
        raw_url = os.getenv("POSTGRES_URL") or os.getenv("POSTGRES_PRISMA_URL") or raw_url
    url = normalize_database_url(raw_url)
    if os.getenv("VERCEL") and url.startswith("sqlite"):
        raise RuntimeError(
            "SQLite cannot be used on Vercel serverless functions. "
            "Set DATABASE_URL (or POSTGRES_URL) to a managed PostgreSQL connection string."
        )
    return url


database_url = resolve_database_url(settings.database_url)
is_sqlite = database_url.startswith("sqlite")
is_vercel = bool(os.getenv("VERCEL"))

# check_same_thread=False is needed for SQLite when used with FastAPI.
connect_args = {"check_same_thread": False} if is_sqlite else {}
engine_kwargs: dict = {"connect_args": connect_args}
if not is_sqlite:
    if is_vercel:
        engine_kwargs["poolclass"] = NullPool
    else:
        engine_kwargs["pool_pre_ping"] = True

engine = create_engine(database_url, **engine_kwargs)


@event.listens_for(engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, _record):
    """SQLite ignores foreign keys unless we switch them on for each connection."""
    if is_sqlite:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """All database models inherit from this class."""


def get_db():
    """FastAPI dependency: gives each request its own DB session, then closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
