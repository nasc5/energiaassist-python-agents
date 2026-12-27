"""One-time SQLite -> PostgreSQL migration for EnergiaAssist application state.

Set DATABASE_URL and SQLITE_SOURCE, back up the source file, then run:
    python -m projects.energiaassist.scripts.migrate_sqlite_to_postgres
The script is idempotent for primary keys/event IDs and does not delete source data.
"""
from __future__ import annotations

import json
import os
import sqlite3

import psycopg
from psycopg.rows import dict_row

from projects.energiaassist.app.database import DATABASE_URL, initialize

SOURCE = os.getenv("SQLITE_SOURCE", "projects/energiaassist/agent.sqlite3")


def _migrate_legacy_events(source: sqlite3.Connection, target) -> int:
    """Preserve old webhook idempotency keys when moving to the outbox schema.

    Legacy events do not contain enough information to safely replay unfinished
    work. Completed records become delivered; incomplete records become dead,
    preventing an old provider retry from silently executing the same event again.
    """
    columns = {row["name"] for row in source.execute("PRAGMA table_info(events)")}
    if "event_id" not in columns:
        return 0

    selected = ["event_id"]
    for optional in ("response", "status", "created_at", "updated_at"):
        if optional in columns:
            selected.append(optional)
    rows = source.execute(f"SELECT {','.join(selected)} FROM events").fetchall()  # nosec B608 - selected columns are allowlisted
    migrated = 0

    for row in rows:
        response = {}
        if row["response"]:
            try:
                response = json.loads(row["response"])
            except (TypeError, json.JSONDecodeError):
                response = {}
        legacy_status = row["status"] if "status" in selected else None
        completed = legacy_status in (None, "completed", "delivered") and bool(row["response"])
        status = "delivered" if completed else "dead"
        result_text = response.get("reply") or response.get("answer")
        session_id = response.get("session_id") or "legacy-migrated"
        created_at = row["created_at"] if "created_at" in selected else None
        updated_at = row["updated_at"] if "updated_at" in selected else created_at

        target.execute(
            """INSERT INTO outbox_events
               (event_id, sender, session_id, message_text, channel, status,
                attempts, result_text, created_at, updated_at, last_error)
               VALUES (%s, %s, %s, %s, 'generic', %s, 0, %s,
                       COALESCE(%s, CURRENT_TIMESTAMP),
                       COALESCE(%s, CURRENT_TIMESTAMP), %s)
               ON CONFLICT (event_id) DO NOTHING""",
            (
                row["event_id"],
                "legacy-migrated",
                session_id,
                "[legacy event; original message unavailable]",
                status,
                result_text,
                created_at,
                updated_at,
                None if completed else "Legacy event was incomplete; manual reconciliation required",
            ),
        )
        migrated += 1
    return migrated


def migrate():
    if not DATABASE_URL.startswith(("postgres://", "postgresql://")):
        raise RuntimeError("DATABASE_URL must point to PostgreSQL")
    if not os.path.exists(SOURCE):
        raise FileNotFoundError(SOURCE)

    initialize()
    source = sqlite3.connect(SOURCE)
    source.row_factory = sqlite3.Row
    try:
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
                if not selected:
                    continue
                rows = source.execute(f"SELECT {','.join(selected)} FROM {table}").fetchall()  # nosec B608 - table/columns come from static migration definitions
                if not rows:
                    continue
                names = ",".join(selected)
                placeholders = ",".join(["%s"] * len(selected))
                conflict = "event_id" if table == "outbox_events" else "id"
                sql = f"INSERT INTO {table} ({names}) VALUES ({placeholders}) ON CONFLICT ({conflict}) DO NOTHING"  # nosec B608 - identifiers are selected from static allowlists
                target.executemany(sql, [tuple(row[column] for column in selected) for row in rows])
                print(f"{table}: {len(rows)} row(s) scanned")

            legacy_count = _migrate_legacy_events(source, target)
            if legacy_count:
                print(f"legacy events: {legacy_count} idempotency key(s) preserved")

            for table in ("messages", "outbox_events"):
                target.execute(
                    "SELECT setval(pg_get_serial_sequence(%s,'id'), "  # nosec B608 - table is a fixed internal allowlist
                    "GREATEST(COALESCE((SELECT MAX(id) FROM " + table + "),1),1), true)",
                    (table,),
                )
    finally:
        source.close()
    print("Migration completed. SQLite source was preserved.")


if __name__ == "__main__":
    migrate()
