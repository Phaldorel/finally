"""Database connection management and initialization."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

from .seed import seed_default_data

# Default DB path: project_root/db/finally.db
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
_DEFAULT_DB_PATH = str(_PROJECT_ROOT / "db" / "finally.db")

DB_PATH: str = os.environ.get("DB_PATH", _DEFAULT_DB_PATH)

_initialized = False


@contextmanager
def get_db() -> Generator[sqlite3.Connection, None, None]:
    """Context manager that yields a sqlite3 connection with row_factory set to Row."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    """Initialize the database: create tables from schema.sql and seed default data.

    Safe to call multiple times — uses CREATE TABLE IF NOT EXISTS and INSERT OR IGNORE.
    """
    global _initialized
    if _initialized:
        return

    # Ensure the directory for the DB file exists
    db_dir = os.path.dirname(DB_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    schema_path = Path(__file__).resolve().parent / "schema.sql"
    schema_sql = schema_path.read_text()

    with get_db() as conn:
        conn.executescript(schema_sql)
        seed_default_data(conn)

    _initialized = True


def reset_initialized() -> None:
    """Reset the initialization flag (for testing purposes)."""
    global _initialized
    _initialized = False
