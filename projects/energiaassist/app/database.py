"""Database access with bounded PostgreSQL pooling and versioned schema migrations."""
from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
ROOT = Path(__file__).resolve().parents[1]
SQLITE_PATH = Path(os.getenv("ENERGIAASSIST_DB", str(ROOT / "agent.sqlite3")))
IS_POSTGRES = DATABASE_URL.startswith(("postgres://", "postgresql://"))
_pool = None


class CompatConnection:
    """Small DB-API adapter so existing qmark SQL works with psycopg."""

    def __init__(self, connection):
        self.connection = connection

    @staticmethod
    def _sql(query: str) -> str:
        return query.replace("?", "%s") if IS_POSTGRES else query

    def execute(self, query: str, params=()):
        return self.connection.execute(self._sql(query), params)

    def executemany(self, query: str, params):
        return self.connection.executemany(self._sql(query), params)

    def commit(self):
        self.connection.commit()

    def rollback(self):
        self.connection.rollback()


def open_pool():
    """Open the process-local pool. Safe to call repeatedly."""
    global _pool
    if not IS_POSTGRES:
        return
    if _pool is None:
        from psycopg.rows import dict_row
        from psycopg_pool import ConnectionPool

        _pool = ConnectionPool(
            conninfo=DATABASE_URL,
            min_size=int(os.getenv("DB_POOL_MIN_SIZE", "1")),
            max_size=int(os.getenv("DB_POOL_MAX_SIZE", "10")),
            timeout=float(os.getenv("DB_POOL_TIMEOUT_SECONDS", "10")),
            kwargs={"row_factory": dict_row, "connect_timeout": 10},
            open=False,
            name="energiaassist",
        )
    if _pool.closed:
        _pool.open(wait=True)


def close_pool():
    global _pool
    if _pool is not None:
        if not _pool.closed:
            _pool.close()
        _pool = None


@contextmanager
def connect():
    if IS_POSTGRES:
        open_pool()
        with _pool.connection() as raw:
            yield CompatConnection(raw)
        return

    SQLITE_PATH.parent.mkdir(parents=True, exist_ok=True)
    raw = sqlite3.connect(SQLITE_PATH, timeout=30)
    raw.execute("PRAGMA busy_timeout=30000")
    raw.row_factory = sqlite3.Row
    try:
        yield CompatConnection(raw)
        raw.commit()
    except Exception:
        raw.rollback()
        raise
    finally:
        raw.close()


def _migration_001(con):
    if IS_POSTGRES:
        con.execute("""CREATE TABLE IF NOT EXISTS messages(
            id BIGSERIAL PRIMARY KEY, session_id TEXT NOT NULL,
            role TEXT NOT NULL, content TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        con.execute("""CREATE TABLE IF NOT EXISTS requests(
            id TEXT PRIMARY KEY, session_id TEXT NOT NULL, category TEXT NOT NULL,
            description TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open',
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        con.execute("""CREATE TABLE IF NOT EXISTS outbox_events(
            id BIGSERIAL PRIMARY KEY, event_id TEXT NOT NULL UNIQUE,
            sender TEXT NOT NULL, session_id TEXT NOT NULL, message_text TEXT NOT NULL,
            channel TEXT NOT NULL DEFAULT 'generic',
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK(status IN ('pending','processing','delivered','dead')),
            attempts INTEGER NOT NULL DEFAULT 0 CHECK(attempts >= 0),
            available_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            locked_until TIMESTAMPTZ, last_error TEXT, result_text TEXT,
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    else:
        con.execute("""CREATE TABLE IF NOT EXISTS messages(
            id INTEGER PRIMARY KEY, session_id TEXT, role TEXT, content TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        con.execute("""CREATE TABLE IF NOT EXISTS events(
            event_id TEXT PRIMARY KEY, response TEXT,
            status TEXT NOT NULL DEFAULT 'completed',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP, lease_expires_at TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS requests(
            id TEXT PRIMARY KEY,session_id TEXT,category TEXT,description TEXT,
            status TEXT DEFAULT 'open',created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        con.execute("""CREATE TABLE IF NOT EXISTS outbox_events(
            id INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT NOT NULL UNIQUE,
            sender TEXT NOT NULL, session_id TEXT NOT NULL, message_text TEXT NOT NULL,
            channel TEXT NOT NULL DEFAULT 'generic', status TEXT NOT NULL DEFAULT 'pending',
            attempts INTEGER NOT NULL DEFAULT 0, available_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            locked_until TEXT, last_error TEXT, result_text TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    con.execute("""CREATE INDEX IF NOT EXISTS idx_outbox_ready
        ON outbox_events(status,available_at,locked_until,id)""")
    con.execute("""CREATE INDEX IF NOT EXISTS idx_messages_session
        ON messages(session_id,id)""")


MIGRATIONS = ((1, "initial_shared_schema", _migration_001),)


def initialize():
    """Apply ordered, idempotent schema migrations once per database."""
    with connect() as con:
        if not IS_POSTGRES:
            con.execute("PRAGMA journal_mode=WAL")
        if IS_POSTGRES:
            con.execute("""CREATE TABLE IF NOT EXISTS schema_migrations(
                version INTEGER PRIMARY KEY, name TEXT NOT NULL,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        else:
            con.execute("""CREATE TABLE IF NOT EXISTS schema_migrations(
                version INTEGER PRIMARY KEY, name TEXT NOT NULL,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        applied = {
            row["version"]
            for row in con.execute("SELECT version FROM schema_migrations").fetchall()
        }
        for version, name, apply in MIGRATIONS:
            if version in applied:
                continue
            apply(con)
            con.execute(
                "INSERT INTO schema_migrations(version,name) VALUES(?,?)",
                (version, name),
            )
