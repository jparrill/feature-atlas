"""Persistent SQLite storage for releases and initial sync results.

Configuration is persisted *before* discovery runs, so a valid release
survives restarts even if Jira is unreachable.
"""

from __future__ import annotations

import json
import sqlite3
import threading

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
CREATE TABLE IF NOT EXISTS source_states (
    release_id INTEGER NOT NULL,
    source TEXT NOT NULL,
    last_ok_at TEXT,
    error TEXT,
    complete INTEGER,
    PRIMARY KEY (release_id, source)
);
CREATE TABLE IF NOT EXISTS prs (
    release_id INTEGER PRIMARY KEY,
    data TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS refresh_schedule (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    jira_minutes INTEGER NOT NULL,
    github_minutes INTEGER NOT NULL
);
"""


class Storage:
    def __init__(self, path: str):
        self._write_lock = threading.Lock()
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)
        if "pr_paused" not in {r["name"] for r in self._conn.execute("PRAGMA table_info(releases)")}:
            self._conn.execute("ALTER TABLE releases ADD COLUMN pr_paused INTEGER NOT NULL DEFAULT 0")
        self._conn.commit()

    def close(self):
        self._conn.close()

    def _write(self, sql, params):
        # Different releases can refresh concurrently on this connection.
        # Keep each transaction and its lastrowid with the initiating request.
        with self._write_lock, self._conn:
            return self._conn.execute(sql, params)

    def create_release(self, value: dict, *, pause_prs=False) -> int:
        now = _now()
        cur = self._write(
            "INSERT INTO releases (name, branch_cut, feature_freeze, code_freeze,"
             " refs, created_at, updated_at, pr_paused) VALUES (?,?,?,?,?,?,?,?)",
            (value["name"], value["branch_cut"], value["feature_freeze"],
             value["code_freeze"], json.dumps(value["references"]), now, now, pause_prs))
        return cur.lastrowid

    def refresh_schedule(self) -> dict | None:
        row = self._conn.execute(
            "SELECT jira_minutes AS jira, github_minutes AS github FROM refresh_schedule").fetchone()
        return dict(row) if row else None

    def set_refresh_schedule(self, jira: int, github: int):
        self._write("INSERT OR REPLACE INTO refresh_schedule VALUES (1, ?, ?)", (jira, github))

    def pr_paused(self, release_id: int) -> bool:
        row = self._conn.execute("SELECT pr_paused FROM releases WHERE id = ?", (release_id,)).fetchone()
        return bool(row and row["pr_paused"])

    def set_pr_paused(self, release_id: int, paused: bool):
        self._write("UPDATE releases SET pr_paused = ? WHERE id = ?", (paused, release_id))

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
        d["pr_paused"] = bool(d["pr_paused"])
        d["references"] = json.loads(d["refs"])
        d.pop("refs")
        return d

    def save_sync_items(self, release_id: int, items: list[dict]):
        now = _now()
        with self._write_lock, self._conn:
            self._conn.executemany(
                "INSERT INTO sync_items (release_id, key, title, status, url, error, synced_at)"
                " VALUES (?,?,?,?,?,?,?)"
                " ON CONFLICT(release_id, key) DO UPDATE SET"
                " title=excluded.title, status=excluded.status,"
                " url=excluded.url, error=excluded.error, synced_at=excluded.synced_at",
                ((release_id, item["key"], item.get("title"), item.get("status"),
                  item.get("url"), item.get("error"), now) for item in items))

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
        self._write(
            "INSERT OR IGNORE INTO manual_refs (release_id, key, kind, added_at)"
            " VALUES (?,?,?,?)", (release_id, key, kind, _now()))

    def manual_refs(self, release_id: int) -> list[dict]:
        rows = self._conn.execute(
            "SELECT key, kind, added_at FROM manual_refs"
            " WHERE release_id = ? ORDER BY key", (release_id,)).fetchall()
        return [dict(r) for r in rows]

    def save_graph(self, release_id: int, discovery: dict):
        """Persist the last valid discovery graph (issues + edges)."""
        self._write(
            "INSERT INTO graph (release_id, data, updated_at) VALUES (?,?,?)"
            " ON CONFLICT(release_id) DO UPDATE SET"
            " data=excluded.data, updated_at=excluded.updated_at",
            (release_id, json.dumps(discovery), _now()))

    def load_graph(self, release_id: int) -> dict | None:
        row = self._conn.execute(
            "SELECT data FROM graph WHERE release_id = ?",
            (release_id,)).fetchone()
        if row is None:
            return None
        return json.loads(row["data"])

    def save_source_state(self, release_id: int, source: str,
                          last_ok_at: str | None = None,
                          error: str | None = None,
                          complete: bool | None = None):
        """Persist the last known state of a source (jira|github).

        ``last_ok_at`` is only set on success; on failure the previous
        timestamp is preserved and ``error`` records the reason.
        """
        self._write(
            "INSERT INTO source_states (release_id, source, last_ok_at, error, complete)"
            " VALUES (?,?,?,?,?)"
            " ON CONFLICT(release_id, source) DO UPDATE SET"
            " last_ok_at=COALESCE(excluded.last_ok_at, source_states.last_ok_at),"
            " error=excluded.error, complete=excluded.complete",
            (release_id, source, last_ok_at, error,
             None if complete is None else int(complete)))

    def source_state(self, release_id: int, source: str) -> dict | None:
        row = self._conn.execute(
            "SELECT last_ok_at, error, complete FROM source_states"
            " WHERE release_id = ? AND source = ?",
            (release_id, source)).fetchone()
        if row is None:
            return None
        return {"last_ok_at": row["last_ok_at"], "error": row["error"],
                "complete": None if row["complete"] is None else bool(row["complete"])}

    def all_releases(self) -> list[dict]:
        rows = self._conn.execute("SELECT * FROM releases ORDER BY id").fetchall()
        return [self._row_to_release(r) for r in rows]

    def save_prs(self, release_id: int, payload: dict):
        """Persist the last valid PR snapshot {prs, associations, coverage}."""
        self._write(
            "INSERT INTO prs (release_id, data, updated_at) VALUES (?,?,?)"
            " ON CONFLICT(release_id) DO UPDATE SET"
            " data=excluded.data, updated_at=excluded.updated_at",
            (release_id, json.dumps(payload), _now()))

    def load_prs(self, release_id: int) -> dict | None:
        row = self._conn.execute(
            "SELECT data FROM prs WHERE release_id = ?",
            (release_id,)).fetchone()
        if row is None:
            return None
        return json.loads(row["data"])


def _now() -> str:
    import datetime
    return datetime.datetime.now(datetime.UTC).isoformat()
