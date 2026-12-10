"""Project paths and database settings, read from environment variables or a .env file."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = PROJECT_ROOT / "sql"
DATA_DIR = PROJECT_ROOT / "data"
EXPORT_DIR = PROJECT_ROOT / "dashboards" / "powerbi" / "data"

load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class DbSettings:
    """Connection settings for the PostgreSQL warehouse."""

    host: str
    port: int
    name: str
    user: str
    password: str

    def sqlalchemy_url(self, database: str | None = None) -> str:
        """Return a SQLAlchemy URL, optionally for a different database on the same server."""
        db = database or self.name
        return f"postgresql+psycopg://{self.user}:{self.password}@{self.host}:{self.port}/{db}"

    def conninfo(self, database: str | None = None) -> str:
        """Return a libpq connection string for psycopg."""
        db = database or self.name
        return (
            f"host={self.host} port={self.port} dbname={db} "
            f"user={self.user} password={self.password}"
        )


def db_settings() -> DbSettings:
    """Read database settings. The defaults match docker-compose.yml."""
    return DbSettings(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5401")),
        name=os.getenv("POSTGRES_DB", "maplecart"),
        user=os.getenv("POSTGRES_USER", "bi"),
        password=os.getenv("POSTGRES_PASSWORD", "bi_local_only"),
    )
