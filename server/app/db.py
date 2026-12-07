"""SQLite connection management, schema initialisation and seeding."""
from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterable

from . import config, seed_data
from .constants import DURATION_TURNS

SCHEMA_PATH = config.BASE_DIR / "schema.sql"


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    """A small synchronous SQLite wrapper with a write lock.

    A single shared connection is used with ``check_same_thread=False`` and a
    re-entrant write lock, which is sufficient for this single-process simulator.
    """

    def __init__(self, path: str) -> None:
        self.path = path
        self._lock = threading.RLock()
        self.conn = sqlite3.connect(path, check_same_thread=False, timeout=30)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.execute("PRAGMA journal_mode = WAL")

    # -- query helpers -------------------------------------------------------
    def fetchone(self, sql: str, params: Iterable[Any] = ()) -> sqlite3.Row | None:
        with self._lock:
            return self.conn.execute(sql, tuple(params)).fetchone()

    def fetchall(self, sql: str, params: Iterable[Any] = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self.conn.execute(sql, tuple(params)).fetchall()

    def execute(self, sql: str, params: Iterable[Any] = ()) -> sqlite3.Cursor:
        with self._lock:
            cur = self.conn.execute(sql, tuple(params))
            self.conn.commit()
            return cur

    def executemany(self, sql: str, seq: Iterable[Iterable[Any]]) -> None:
        with self._lock:
            self.conn.executemany(sql, [tuple(p) for p in seq])
            self.conn.commit()

    @contextmanager
    def transaction(self):
        """Group multiple statements into a single committed transaction."""
        with self._lock:
            try:
                self.conn.execute("BEGIN")
                yield self.conn
                self.conn.commit()
            except Exception:
                self.conn.rollback()
                raise

    # -- lifecycle -----------------------------------------------------------
    def init(self) -> None:
        with self._lock:
            self.conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
            self.conn.commit()
        self.seed_if_empty()

    def seed_if_empty(self) -> None:
        if self.fetchone("SELECT COUNT(*) AS n FROM countries")["n"]:
            return
        now = utcnow()
        with self.transaction() as conn:
            for row in seed_data.country_rows():
                cols = ", ".join(row.keys())
                marks = ", ".join("?" for _ in row)
                conn.execute(
                    f"INSERT INTO countries ({cols}, updated_at) VALUES ({marks}, ?)",
                    (*row.values(), now),
                )

            # Initial game points at Germany (created first in the seed list).
            de = conn.execute("SELECT id FROM countries WHERE iso_code='DE'").fetchone()
            conn.execute(
                "INSERT INTO game_state (id, country_id, current_turn, current_date, status, created_at, updated_at)"
                " VALUES (1, ?, 1, ?, 'active', ?, ?)",
                (de["id"], config.START_DATE, now, now),
            )

            for pol in seed_data.INITIAL_EU_POLICIES:
                conn.execute(
                    "INSERT INTO eu_policies (title, type, description, effects_json, target_countries_json, status, enacted_turn, created_at)"
                    " VALUES (?,?,?,?,?,?,?,?)",
                    (pol["title"], pol["type"], pol["description"],
                     json.dumps(pol["effects"]), json.dumps(pol["target_countries"]),
                     pol["status"], 1 if pol["status"] == "enacted" else None, now),
                )

            for story in seed_data.INITIAL_NEWS:
                dur = story["impact_duration"]
                conn.execute(
                    "INSERT INTO news (title, source, summary, category, impact_type, impact_strength,"
                    " impact_duration, effects_json, affected_countries_json, published_at, is_real, applied, turns_remaining, turn_created)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?,0,0,?,1)",
                    (story["title"], story["source"], story["summary"], story["category"],
                     story["impact_type"], story["impact_strength"], dur,
                     json.dumps(story["effects"]), json.dumps(story["affected_countries"]),
                     now, DURATION_TURNS[dur]),
                )

            # A handful of diplomatic relationships to make the world feel alive.
            pairs = [("DE", "FR", 70, 1, 1), ("DE", "PL", 55, 1, 1), ("FR", "IT", 60, 1, 1),
                     ("RO", "MD", 65, 0, 1), ("PL", "UA", 75, 1, 1), ("GR", "TR", 20, 0, 0)]
            ids = {r["iso_code"]: r["id"] for r in conn.execute("SELECT id, iso_code FROM countries")}
            for a, b, score, alliance, trade in pairs:
                if a in ids and b in ids:
                    conn.execute(
                        "INSERT OR IGNORE INTO diplomatic_relations (country_a, country_b, relation_score, alliance, trade_agreement, status, updated_at)"
                        " VALUES (?,?,?,?,?,?,?)",
                        (ids[a], ids[b], score, alliance, trade,
                         "ally" if alliance else "neutral", now),
                    )


db = Database(str(config.DB_PATH))
