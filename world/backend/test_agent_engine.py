import asyncio
import sqlite3
import tempfile
import unittest
from pathlib import Path

from agent_engine import AgentEngine


class AgentEngineTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "world.sqlite3"
        with sqlite3.connect(self.db_path) as db:
            db.executescript("""
                CREATE TABLE agents (
                    id TEXT PRIMARY KEY, name TEXT NOT NULL, personality TEXT NOT NULL,
                    color TEXT NOT NULL, x REAL NOT NULL, z REAL NOT NULL,
                    balance REAL NOT NULL, created_at TEXT NOT NULL
                );
                CREATE TABLE events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL,
                    summary TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL
                );
                INSERT INTO agents VALUES (
                    'resident-001', 'Mira Sol', 'Curious and observant',
                    '#c7df91', 0, 0, 100, '2026-01-01T00:00:00+00:00'
                );
            """)
        self.events = []
        async def emit(event):
            self.events.append(event)
        self.engine = AgentEngine(self.db_path, emit, interval=0.01)
        self.engine.initialize()

    async def asyncTearDown(self):
        self.temp.cleanup()

    async def test_decision_changes_world_and_is_remembered(self):
        event = await self.engine.tick()
        with sqlite3.connect(self.db_path) as db:
            position = db.execute("SELECT x, z FROM agents WHERE id='resident-001'").fetchone()
            memory_count = db.execute(
                "SELECT COUNT(*) FROM agent_memories WHERE agent_id='resident-001'"
            ).fetchone()[0]
        self.assertEqual(position, (0.0, 0.0))
        self.assertEqual(memory_count, 1)
        self.assertEqual(event["kind"], "agent_action")
        self.assertEqual(len(self.events), 1)
        self.assertEqual(self.engine.status()["decisions"], 1)
        self.assertEqual(self.engine.status()["inventory"]["wood"], 4)

    async def test_agent_gathers_builds_and_invents_persistently(self):
        for _ in range(16):
            await self.engine.tick()
        with sqlite3.connect(self.db_path) as db:
            buildings = db.execute("SELECT kind FROM buildings WHERE owner_id='resident-001'").fetchall()
            inventions = db.execute("SELECT name FROM inventions WHERE agent_id='resident-001'").fetchall()
        self.assertEqual(buildings[0][0], "shelter")
        self.assertEqual(buildings[1][0], "workshop")
        self.assertEqual(inventions[0][0], "Improved joinery")

    async def test_memory_and_decision_count_survive_engine_restart(self):
        await self.engine.tick()
        restarted = AgentEngine(self.db_path, self.engine.emit)
        restarted.initialize()
        self.assertEqual(restarted.status()["decisions"], 1)
        self.assertEqual(len(restarted.memories()), 1)


if __name__ == "__main__":
    unittest.main()
