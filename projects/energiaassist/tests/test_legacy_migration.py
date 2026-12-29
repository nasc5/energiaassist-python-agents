import json
import sqlite3

from projects.energiaassist.scripts.migrate_sqlite_to_postgres import (
    _migrate_legacy_events,
)


class RecordingTarget:
    def __init__(self):
        self.calls = []

    def execute(self, sql, params):
        self.calls.append((sql, params))


def test_legacy_event_ids_are_preserved_without_replaying_incomplete_events():
    source = sqlite3.connect(":memory:")
    source.row_factory = sqlite3.Row
    source.execute(
        """CREATE TABLE events(
            event_id TEXT PRIMARY KEY, response TEXT, status TEXT,
            created_at TEXT, updated_at TEXT
        )"""
    )
    source.execute(
        "INSERT INTO events VALUES(?,?,?,?,?)",
        ("evt-done", json.dumps({"reply": "Resposta antiga", "session_id": "wa-123"}),
         "completed", "2026-01-01 10:00:00", "2026-01-01 10:00:01"),
    )
    source.execute(
        "INSERT INTO events VALUES(?,?,?,?,?)",
        ("evt-processing", None, "processing", "2026-01-02 10:00:00", None),
    )
    target = RecordingTarget()

    migrated = _migrate_legacy_events(source, target)

    assert migrated == 2
    completed = target.calls[0][1]
    unfinished = target.calls[1][1]
    assert completed[0] == "evt-done"
    assert completed[4] == "delivered"
    assert completed[5] == "Resposta antiga"
    assert completed[2] == "wa-123"
    assert unfinished[0] == "evt-processing"
    assert unfinished[4] == "dead"
    assert "manual reconciliation" in unfinished[8]
    assert all("ON CONFLICT (event_id) DO NOTHING" in call[0] for call in target.calls)
