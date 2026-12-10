"""Tiny SQLite store. One table; events are replaced per source on each import."""
import os
import sqlite3
from contextlib import contextmanager

from .models import Event

DB_PATH = os.getenv("DB_PATH", "sast.db")


@contextmanager
def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init() -> None:
    with connect() as c:
        c.execute(
            """CREATE TABLE IF NOT EXISTS events (
                id TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                data TEXT NOT NULL,
                done INTEGER NOT NULL DEFAULT 0
            )"""
        )


def replace_source(source: str, events: list[Event]) -> int:
    """Swap in a fresh import for one source, keeping the user's 'done' checkmarks."""
    with connect() as c:
        done = {r["id"] for r in c.execute("SELECT id FROM events WHERE source=? AND done=1", (source,))}
        c.execute("DELETE FROM events WHERE source=?", (source,))
        c.executemany(
            "INSERT OR REPLACE INTO events (id, source, data, done) VALUES (?,?,?,?)",
            [(e.id, source, e.model_dump_json(), int(e.id in done)) for e in events],
        )
    return len(events)


def all_events() -> list[Event]:
    with connect() as c:
        rows = c.execute("SELECT data, done FROM events").fetchall()
    out = [Event.model_validate_json(r["data"]).model_copy(update={"done": bool(r["done"])}) for r in rows]
    return sorted(out, key=lambda e: e.start)


def set_done(event_id: str, done: bool) -> bool:
    with connect() as c:
        cur = c.execute("UPDATE events SET done=? WHERE id=?", (int(done), event_id))
        return cur.rowcount > 0


def clear_source(source: str) -> None:
    with connect() as c:
        c.execute("DELETE FROM events WHERE source=?", (source,))
