"""SQLite storage for visa-ready-forge review runs."""

import os
import sqlite3

DB_PATH = os.environ.get(
    "VISA_READY_DB",
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                 "data", "visa_ready.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    title TEXT,
    destination TEXT,
    score INTEGER,
    verdict TEXT,
    profile TEXT,
    brief TEXT,
    result TEXT,
    rating INTEGER,
    notes TEXT
);
"""


def _connect():
    directory = os.path.dirname(DB_PATH)
    if directory and not os.path.isdir(directory):
        os.makedirs(directory, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _connect() as conn:
        conn.executescript(SCHEMA)


def save_run(result, brief, title=None, destination=None, rating=None,
             notes=None, profile=None):
    import json
    init_db()
    trip = result.get("trip") or {}
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO runs (created_at, title, destination, score, verdict,"
            " profile, brief, result, rating, notes)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (_now(), title or trip.get("title") or "Untitled trip",
             destination or _destination_label(result), result.get("score", 0),
             result.get("verdict", ""), profile or result.get("profile", ""),
             brief, json.dumps(result), rating, notes))
        conn.commit()
        return cur.lastrowid


def _destination_label(result):
    names = []
    for d in result.get("destinations", []):
        if d.get("name"):
            names.append(d["name"])
    for t in result.get("transit", []):
        if t.get("name"):
            names.append(t["name"])
    seen = []
    for n in names:
        if n not in seen:
            seen.append(n)
    return ", ".join(seen)


def _now():
    from datetime import datetime
    return datetime.now().isoformat(timespec="seconds")


def list_runs(limit=50):
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, created_at, title, destination, score, verdict,"
            " profile, rating, notes FROM runs ORDER BY id DESC LIMIT ?",
            (limit,)).fetchall()
    return [dict(r) for r in rows]


def get_run(run_id):
    init_db()
    with _connect() as conn:
        row = conn.execute("SELECT * FROM runs WHERE id = ?",
                           (run_id,)).fetchone()
    return dict(row) if row else None


def update_run(run_id, rating=None, notes=None):
    init_db()
    fields = []
    values = []
    if rating is not None:
        fields.append("rating = ?")
        values.append(rating)
    if notes is not None:
        fields.append("notes = ?")
        values.append(notes)
    if not fields:
        return get_run(run_id)
    values.append(run_id)
    with _connect() as conn:
        conn.execute("UPDATE runs SET %s WHERE id = ?" % ", ".join(fields),
                     values)
        conn.commit()
    return get_run(run_id)


def delete_run(run_id):
    init_db()
    with _connect() as conn:
        conn.execute("DELETE FROM runs WHERE id = ?", (run_id,))
        conn.commit()
    return True
