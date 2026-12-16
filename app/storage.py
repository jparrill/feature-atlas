"""Persistent SQLite storage for releases and initial sync results.

Configuration is persisted *before* discovery runs, so a valid release
survives restarts even if Jira is unreachable.
"""

from __future__ import annotations

import json
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS releases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    branch_cut TEXT NOT NULL,
    feature_freeze TEXT,
    code_freeze TEXT,
    refs TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sync_items (
    release_id INTEGER NOT NULL,
    key TEXT NOT NULL,
    title TEXT,
    status TEXT,
    url TEXT,
    error TEXT,
    synced_at TEXT,
    PRIMARY KEY (release_id, key)
);
CREATE TABLE IF NOT EXISTS manual_refs (
    release_id INTEGER NOT NULL,
    key TEXT NOT NULL,
    kind TEXT NOT NULL,
    added_at TEXT NOT NULL,
    PRIMARY KEY (release_id, key)
);
CREATE TABLE IF NOT EXISTS graph (
    release_id INTEGER PRIMARY KEY,
    data TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


class Storage:
    def __init__(self, path: str):
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    def close(self):
        self._conn.close()

    def create_release(self, value: dict) -> int:
        now = _now()
        cur = self._conn.execute(
            "INSERT INTO releases (name, branch_cut, feature_freeze, code_freeze,"
            " refs, created_at, updated_at) VALUES (?,?,?,?,?,?,?)",
            (value["name"], value["branch_cut"], value["feature_freeze"],
             value["code_freeze"], json.dumps(value["references"]), now, now))
        self._conn.commit()
        return cur.lastrowid

    def latest_release(self) -> dict | None:
        row = self._conn.execute(
            "SELECT * FROM releases ORDER BY id DESC LIMIT 1").fetchone()
        if row is None:
            return None
        return self._row_to_release(row)

    def get_release(self, release_id: int) -> dict | None:
        row = self._conn.execute(
            "SELECT * FROM releases WHERE id = ?", (release_id,)).fetchone()
        return None if row is None else self._row_to_release(row)

    @staticmethod
    def _row_to_release(row: sqlite3.Row) -> dict:
        d = dict(row)
        d["references"] = json.loads(d["refs"])
        d.pop("refs")
        return d

    def save_sync_items(self, release_id: int, items: list[dict]):
        now = _now()
        for item in items:
            self._conn.execute(
                "INSERT INTO sync_items (release_id, key, title, status, url, error, synced_at)"
                " VALUES (?,?,?,?,?,?,?)"
                " ON CONFLICT(release_id, key) DO UPDATE SET"
                " title=excluded.title, status=excluded.status,"
                " url=excluded.url, error=excluded.error, synced_at=excluded.synced_at",
                (release_id, item["key"], item.get("title"), item.get("status"),
                 item.get("url"), item.get("error"), now))
        self._conn.commit()

    def sync_items(self, release_id: int) -> list[dict]:
        rows = self._conn.execute(
            "SELECT key, title, status, url, error, synced_at FROM sync_items"
            " WHERE release_id = ? ORDER BY key", (release_id,)).fetchall()
        return [dict(r) for r in rows]

    def add_manual_ref(self, release_id: int, key: str, kind: str):
        """Record an explicit user addition (initiative/epic/bug/related).

        Idempotent per key; the kind of the first addition wins. Manual refs
        survive re-discovery and restarts.
        """
        self._conn.execute(
            "INSERT OR IGNORE INTO manual_refs (release_id, key, kind, added_at)"
            " VALUES (?,?,?,?)", (release_id, key, kind, _now()))
        self._conn.commit()

    def manual_refs(self, release_id: int) -> list[dict]:
        rows = self._conn.execute(
            "SELECT key, kind, added_at FROM manual_refs"
            " WHERE release_id = ? ORDER BY key", (release_id,)).fetchall()
        return [dict(r) for r in rows]

    def save_graph(self, release_id: int, discovery: dict):
        """Persist the last valid discovery graph (issues + edges)."""
        self._conn.execute(
            "INSERT INTO graph (release_id, data, updated_at) VALUES (?,?,?)"
            " ON CONFLICT(release_id) DO UPDATE SET"
            " data=excluded.data, updated_at=excluded.updated_at",
            (release_id, json.dumps(discovery), _now()))
        self._conn.commit()

    def load_graph(self, release_id: int) -> dict | None:
        row = self._conn.execute(
            "SELECT data FROM graph WHERE release_id = ?",
            (release_id,)).fetchone()
        if row is None:
            return None
        return json.loads(row["data"])


def _now() -> str:
    import datetime
    return datetime.datetime.now(datetime.UTC).isoformat()
