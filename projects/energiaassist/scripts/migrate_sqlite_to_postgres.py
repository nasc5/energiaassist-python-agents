"""One-time SQLite -> PostgreSQL migration for EnergiaAssist application state.

Set DATABASE_URL and SQLITE_SOURCE, back up the source file, then run:
    python -m projects.energiaassist.scripts.migrate_sqlite_to_postgres
The script is idempotent for primary keys/event IDs and does not delete source data.
"""
from __future__ import annotations

import os
import sqlite3

import psycopg
from psycopg.rows import dict_row

from projects.energiaassist.app.database import DATABASE_URL, initialize

SOURCE = os.getenv("SQLITE_SOURCE", "projects/energiaassist/agent.sqlite3")


def migrate():
    if not DATABASE_URL.startswith(("postgres://", "postgresql://")):
        raise RuntimeError("DATABASE_URL must point to PostgreSQL")
    if not os.path.exists(SOURCE):
        raise FileNotFoundError(SOURCE)

    initialize()
    source = sqlite3.connect(SOURCE)
    source.row_factory = sqlite3.Row
    with source, psycopg.connect(DATABASE_URL, row_factory=dict_row) as target:
        for table, columns in (
            ("messages", ("id", "session_id", "role", "content", "created_at")),
            ("requests", ("id", "session_id", "category", "description", "status", "created_at")),
            ("outbox_events", (
                "id", "event_id", "sender", "session_id", "message_text", "channel",
                "status", "attempts", "available_at", "locked_until", "last_error",
                "result_text", "created_at", "updated_at",
            )),
        ):
            source_columns = {row["name"] for row in source.execute(f"PRAGMA table_info({table})")}
            if not source_columns:
                continue
            selected = [column for column in columns if column in source_columns]
            rows = source.execute(f"SELECT {','.join(selected)} FROM {table}").fetchall()
            if not rows:
                continue
            names = ",".join(selected)
            placeholders = ",".join(["%s"] * len(selected))
            conflict = "event_id" if table == "outbox_events" else "id"
            if table == "requests":
                conflict = "id"
            sql = f"INSERT INTO {table} ({names}) VALUES ({placeholders}) ON CONFLICT ({conflict}) DO NOTHING"
            target.executemany(sql, [tuple(row[column] for column in selected) for row in rows])
            print(f"{table}: {len(rows)} row(s) scanned")

        for table in ("messages", "outbox_events"):
            target.execute(
                "SELECT setval(pg_get_serial_sequence(%s,'id'), "
                "GREATEST(COALESCE((SELECT MAX(id) FROM " + table + "),1),1), true)",
                (table,),
            )
    source.close()
    print("Migration completed. SQLite source was preserved.")


if __name__ == "__main__":
    migrate()
