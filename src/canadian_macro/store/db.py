"""SQLite connection and idempotent schema setup."""

import math
import sqlite3
from decimal import Decimal, InvalidOperation
from pathlib import Path

from canadian_macro.store.schema import CORE_DDL, SCHEMA_VERSION


class SchemaVersionError(RuntimeError):
    """The database was created by a different, incompatible version of this app."""


def connect(path: Path | str) -> sqlite3.Connection:
    """Open the database with foreign keys enforced (SQLite leaves them off by default)."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Create the CORE tables if missing. Safe to call repeatedly; never touches existing rows.

    There is no automatic migration: an older database is refused and left as it was.
    """
    version: int = conn.execute("PRAGMA user_version").fetchone()[0]
    if version > SCHEMA_VERSION:
        raise SchemaVersionError(
            f"database schema version {version} is newer than supported {SCHEMA_VERSION}"
        )
    if 0 < version < SCHEMA_VERSION:  # 0 means a new, empty database
        raise SchemaVersionError(
            f"database schema version {version} is older than {SCHEMA_VERSION}. "
            "Move the database file aside and run refresh again."
        )
    conn.executescript(CORE_DDL)
    if version < SCHEMA_VERSION:
        conn.execute(f"PRAGMA user_version = {int(SCHEMA_VERSION)}")


def parse_value_num(value: str | None) -> float | None:
    """Best-effort float for analysis convenience. ``None`` when ``value`` is not a plain number.

    The exact decimal string in ``value`` stays the source of truth; never use this for checks.
    """
    if value is None or "_" in value:
        return None
    try:
        number = Decimal(value)
    except InvalidOperation:
        return None
    if not number.is_finite():
        return None
    result = float(number)
    return result if math.isfinite(result) else None
