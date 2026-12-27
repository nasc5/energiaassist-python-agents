"""Database access for SQLite development and PostgreSQL deployments."""
from __future__ import annotations

import os
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
ROOT = Path(__file__).resolve().parents[1]
SQLITE_PATH = Path(os.getenv("ENERGIAASSIST_DB", str(ROOT / "agent.sqlite3")))
IS_POSTGRES = DATABASE_URL.startswith(("postgres://", "postgresql://"))


class CompatConnection:
    """Small DB-API adapter so existing qmark SQL works with psycopg."""

    def __init__(self, connection):
        self.connection = connection

    @staticmethod
    def _sql(query: str) -> str:
        # Project SQL uses qmark placeholders only; no literal '?' occurs in SQL.
        return query.replace("?", "%s")

    def execute(self, query: str, params=()):
        return self.connection.execute(self._sql(query), params)

    def commit(self):
        self.connection.commit()

    def rollback(self):
        self.connection.rollback()


@contextmanager
def connect():
    if IS_POSTGRES:
        import psycopg
        from psycopg.rows import dict_row

        with psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=10) as raw:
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


def initialize():
    with connect() as con:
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
            con.execute("""CREATE INDEX IF NOT EXISTS idx_outbox_ready
                ON outbox_events(status, available_at, locked_until, id)""")
            con.execute("""CREATE INDEX IF NOT EXISTS idx_messages_session
                ON messages(session_id, id)""")
        else:
            con.execute("PRAGMA journal_mode=WAL")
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
