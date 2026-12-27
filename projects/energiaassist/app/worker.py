"""Durable SQLite outbox worker for the EnergiaAssist prototype.

Run one or more processes against the same local database file. For true
multi-host scaling, replace the SQLite claim backend with PostgreSQL SKIP LOCKED.
"""
from __future__ import annotations

import asyncio
import os
import sqlite3
import time
from pathlib import Path

from projects.energiaassist.app.main import DB, init, run_agent, send_whatsapp_message

LEASE_SECONDS = int(os.getenv("OUTBOX_LEASE_SECONDS", "120"))
POLL_SECONDS = float(os.getenv("OUTBOX_POLL_SECONDS", "1"))
MAX_ATTEMPTS = int(os.getenv("OUTBOX_MAX_ATTEMPTS", "8"))


def claim_one():
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB, timeout=30)
    con.row_factory = sqlite3.Row
    try:
        con.execute("BEGIN IMMEDIATE")
        con.execute(
            """UPDATE outbox_events SET status='dead',
               last_error=COALESCE(last_error,'Processing lease expired at max attempts'),
               locked_until=NULL,updated_at=CURRENT_TIMESTAMP
               WHERE status='processing' AND attempts>=?
                 AND locked_until < CURRENT_TIMESTAMP""",
            (MAX_ATTEMPTS,),
        )
        row = con.execute(
            """SELECT * FROM outbox_events
               WHERE attempts < ? AND (
                 (status='pending' AND available_at <= CURRENT_TIMESTAMP) OR
                 (status='processing' AND locked_until < CURRENT_TIMESTAMP)
               )
               ORDER BY id LIMIT 1""",
            (MAX_ATTEMPTS,),
        ).fetchone()
        if row is None:
            con.commit()
            return None
        updated = con.execute(
            """UPDATE outbox_events
               SET status='processing', attempts=attempts+1,
                   locked_until=datetime('now', ?), updated_at=CURRENT_TIMESTAMP
               WHERE id=? AND (
                 status='pending' OR
                 (status='processing' AND locked_until < CURRENT_TIMESTAMP)
               )""",
            (f"+{LEASE_SECONDS} seconds", row["id"]),
        )
        if updated.rowcount != 1:
            con.rollback()
            return None
        claimed = dict(row)
        claimed["attempts"] = row["attempts"] + 1
        con.commit()
        return claimed
    finally:
        con.close()


def finish(event_id: str, status: str, error: str | None = None):
    with sqlite3.connect(DB, timeout=30) as con:
        con.execute(
            """UPDATE outbox_events SET status=?, last_error=?,
               locked_until=NULL, updated_at=CURRENT_TIMESTAMP
               WHERE event_id=?""",
            (status, error[:1000] if error else None, event_id),
        )


def retry(event: dict, exc: Exception):
    attempts = event["attempts"]
    if attempts >= MAX_ATTEMPTS:
        finish(event["event_id"], "dead", repr(exc))
        return
    delay = min(300, 2 ** min(attempts, 8))
    with sqlite3.connect(DB, timeout=30) as con:
        con.execute(
            """UPDATE outbox_events SET status='pending',
               available_at=datetime('now', ?), locked_until=NULL,
               last_error=?, updated_at=CURRENT_TIMESTAMP
               WHERE event_id=?""",
            (f"+{delay} seconds", repr(exc)[:1000], event["event_id"]),
        )


async def process(event: dict):
    with sqlite3.connect(DB, timeout=30) as con:
        con.row_factory = sqlite3.Row
        row = con.execute(
            "SELECT result_text FROM outbox_events WHERE event_id=?",
            (event["event_id"],),
        ).fetchone()
    answer = row["result_text"] if row else None
    if answer is None:
        answer, mode = await run_agent(event["message_text"], event["session_id"])
        with sqlite3.connect(DB, timeout=30) as con:
            con.execute("BEGIN IMMEDIATE")
            current = con.execute(
                "SELECT result_text FROM outbox_events WHERE event_id=?",
                (event["event_id"],),
            ).fetchone()
            if current and current[0] is None:
                con.execute(
                    "INSERT INTO messages(session_id,role,content) VALUES(?,?,?)",
                    (event["session_id"], "user", event["message_text"]),
                )
                con.execute(
                    "INSERT INTO messages(session_id,role,content) VALUES(?,?,?)",
                    (event["session_id"], "assistant", answer),
                )
                con.execute(
                    "UPDATE outbox_events SET result_text=?,updated_at=CURRENT_TIMESTAMP WHERE event_id=?",
                    (answer, event["event_id"]),
                )
            elif current:
                answer = current[0]
            con.commit()
    if event["channel"] == "whatsapp":
        delivery = await send_whatsapp_message(event["sender"], answer)
        if delivery.get("status") != "sent":
            raise RuntimeError(f"WhatsApp delivery is not configured: {delivery.get('detail', 'unknown status')}")
    finish(event["event_id"], "delivered")


async def run_worker():
    init()
    while True:
        event = claim_one()
        if event is None:
            await asyncio.sleep(POLL_SECONDS)
            continue
        try:
            await process(event)
        except Exception as exc:
            retry(event, exc)


if __name__ == "__main__":
    asyncio.run(run_worker())
