from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.lock = threading.RLock()
        with self.connection() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    detail TEXT NOT NULL DEFAULT '{}'
                );
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    content TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS world (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS geometry (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    data TEXT NOT NULL
                );
            """)
            defaults = {
                "position": {"x": 5000.0, "y": 5000.0},
                "world_size_m": 10000,
                "started_at": now(),
                "agent_status": "stopped",
            }
            for key, value in defaults.items():
                db.execute(
                    "INSERT OR IGNORE INTO world(key, value) VALUES (?, ?)",
                    (key, json.dumps(value)),
                )

    def connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        db = self.connect()
        try:
            yield db
            db.commit()
        finally:
            db.close()

    def event(self, kind: str, summary: str, detail: dict[str, Any] | None = None) -> None:
        with self.lock, self.connection() as db:
            db.execute(
                "INSERT INTO events(created_at, kind, summary, detail) VALUES (?, ?, ?, ?)",
                (now(), kind, summary, json.dumps(detail or {})),
            )

    def events(self, limit: int = 80) -> list[dict[str, Any]]:
        with self.lock, self.connection() as db:
            rows = db.execute(
                "SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        result = []
        for row in reversed(rows):
            item = dict(row)
            item["detail"] = json.loads(item["detail"])
            result.append(item)
        return result

    def remember(self, content: str) -> None:
        with self.lock, self.connection() as db:
            db.execute(
                "INSERT INTO memories(created_at, content) VALUES (?, ?)",
                (now(), content[:4000]),
            )

    def memories(self, limit: int = 30) -> list[dict[str, Any]]:
        with self.lock, self.connection() as db:
            rows = db.execute(
                "SELECT * FROM memories ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(row) for row in reversed(rows)]

    def add_geometry(self, data: dict[str, Any]) -> dict[str, Any]:
        with self.lock, self.connection() as db:
            count = db.execute("SELECT COUNT(*) FROM geometry").fetchone()[0]
            if count >= 10000:
                raise ValueError("The world has reached its geometry storage limit")
            cursor = db.execute(
                "INSERT INTO geometry(created_at, data) VALUES (?, ?)",
                (now(), json.dumps(data)),
            )
            return {"id": cursor.lastrowid, "data": data}

    def geometry(self, limit: int = 1000) -> list[dict[str, Any]]:
        with self.lock, self.connection() as db:
            rows = db.execute(
                "SELECT id, created_at, data FROM geometry ORDER BY id DESC LIMIT ?",
                (min(max(limit, 1), 10000),),
            ).fetchall()
        return [
            {"id": row["id"], "created_at": row["created_at"], **json.loads(row["data"])}
            for row in reversed(rows)
        ]

    def get_world(self) -> dict[str, Any]:
        with self.lock, self.connection() as db:
            rows = db.execute("SELECT key, value FROM world").fetchall()
        return {row["key"]: json.loads(row["value"]) for row in rows}

    def set_world(self, key: str, value: Any) -> None:
        if key in {"world_size_m", "started_at"}:
            raise ValueError(f"{key} is immutable")
        with self.lock, self.connection() as db:
            db.execute(
                "INSERT INTO world(key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, json.dumps(value)),
            )

    def counts(self) -> tuple[int, int]:
        with self.lock, self.connection() as db:
            events = db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            memories = db.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
        return events, memories

    def status(self, running: bool, model: str) -> dict[str, Any]:
        world = self.get_world()
        event_count, memory_count = self.counts()
        return {
            "running": running,
            "model": model,
            "position": world["position"],
            "world_size_m": world["world_size_m"],
            "area_hectares": world["world_size_m"] ** 2 / 10_000,
            "started_at": world["started_at"],
            "event_count": event_count,
            "memory_count": memory_count,
        }
