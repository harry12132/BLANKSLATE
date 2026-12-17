from __future__ import annotations

import asyncio
import json
import math
import os
import sqlite3
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Awaitable, Callable

EventSink = Callable[[dict[str, Any]], Awaitable[None]]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class AgentEngine:
    """Persistent autonomous worker for the first BLANKSLATE inhabitant."""

    def __init__(self, db_path: Path, emit: EventSink, interval: float = 8.0):
        self.db_path = db_path
        self.emit = emit
        self.interval = interval
        self.agent_id = os.getenv("BLANKSLATE_FIRST_AGENT", "resident-001")
        self.model_url = os.getenv("BLANKSLATE_LLM_BASE_URL", "").strip()
        self.model_name = os.getenv("BLANKSLATE_LLM_MODEL", "qwen3:4b")
        self.api_key = os.getenv("BLANKSLATE_LLM_API_KEY", "").strip()
        self._running = False

    def connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.db_path, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        return db

    def initialize(self) -> None:
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS agent_state (
                    agent_id TEXT PRIMARY KEY REFERENCES agents(id),
                    goal_x REAL,
                    goal_z REAL,
                    goal_label TEXT NOT NULL DEFAULT 'Looking around',
                    mood TEXT NOT NULL DEFAULT 'curious',
                    decision_count INTEGER NOT NULL DEFAULT 0,
                    last_action TEXT NOT NULL DEFAULT 'Arrived',
                    last_thought TEXT NOT NULL DEFAULT 'Taking in the new surroundings.',
                    last_seen TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS agent_memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_id TEXT NOT NULL REFERENCES agents(id),
                    kind TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_agent_memories_recent
                    ON agent_memories(agent_id, id DESC);
                CREATE TABLE IF NOT EXISTS agent_actions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_id TEXT NOT NULL REFERENCES agents(id),
                    action TEXT NOT NULL,
                    rationale TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS agent_inventory (
                    agent_id TEXT PRIMARY KEY REFERENCES agents(id),
                    wood INTEGER NOT NULL DEFAULT 0,
                    stone INTEGER NOT NULL DEFAULT 0,
                    research INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS buildings (
                    id TEXT PRIMARY KEY, owner_id TEXT NOT NULL REFERENCES agents(id),
                    kind TEXT NOT NULL, name TEXT NOT NULL, x REAL NOT NULL, z REAL NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS inventions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, agent_id TEXT NOT NULL REFERENCES agents(id),
                    name TEXT NOT NULL, description TEXT NOT NULL, created_at TEXT NOT NULL,
                    UNIQUE(agent_id, name)
                );
            """)
            agent = db.execute("SELECT id FROM agents WHERE id=?", (self.agent_id,)).fetchone()
            if agent:
                db.execute(
                    """INSERT OR IGNORE INTO agent_state
                       (agent_id, goal_label, last_seen) VALUES (?, 'Looking around', ?)""",
                    (self.agent_id, utc_now()),
                )
                db.execute("INSERT OR IGNORE INTO agent_inventory(agent_id) VALUES(?)", (self.agent_id,))

    def _recent_memories(self, db: sqlite3.Connection) -> list[str]:
        rows = db.execute(
            "SELECT content FROM agent_memories WHERE agent_id=? ORDER BY id DESC LIMIT 6",
            (self.agent_id,),
        ).fetchall()
        return [row["content"] for row in reversed(rows)]

    def _inventory_snapshot(self) -> dict[str, int]:
        with self.connect() as db:
            row = db.execute("SELECT wood,stone,research FROM agent_inventory WHERE agent_id=?",
                             (self.agent_id,)).fetchone()
        return dict(row) if row else {"wood": 0, "stone": 0, "research": 0}

    def _building_count(self) -> int:
        with self.connect() as db:
            return int(db.execute("SELECT COUNT(*) FROM buildings WHERE owner_id=?",
                                  (self.agent_id,)).fetchone()[0])

    def _invention_count(self) -> int:
        with self.connect() as db:
            return int(db.execute("SELECT COUNT(*) FROM inventions WHERE agent_id=?",
                                  (self.agent_id,)).fetchone()[0])

    def _policy_decision(self, agent: sqlite3.Row, state: sqlite3.Row,
                         memories: list[str]) -> dict[str, Any]:
        count = int(state["decision_count"])
        x, z = float(agent["x"]), float(agent["z"])
        gx, gz = state["goal_x"], state["goal_z"]
        if gx is None or gz is None or math.hypot(float(gx) - x, float(gz) - z) < 28 or count % 9 == 8:
            angle = (count * 2.399963229728653) % (math.pi * 2)
            radius = 180 + ((count * 73) % 240)
            gx = max(-4800, min(4800, x + math.cos(angle) * radius))
            gz = max(-4800, min(4800, z + math.sin(angle) * radius))
            label = ["the open ground", "a quieter stretch", "the nearby ridge", "an unfamiliar area"][count % 4]
        else:
            label = state["goal_label"]

        inventory = self._inventory_snapshot()
        buildings = self._building_count()
        inventions = self._invention_count()
        if inventory["wood"] < 12:
            return {"action": "gather", "resource": "wood", "amount": 4, "goal_x": gx,
                    "goal_z": gz, "goal_label": "finding useful materials",
                    "rationale": "I need materials before I can make something permanent.",
                    "memory": "Collected wood for future construction.", "mood": "focused",
                    "mode": "intrinsic-policy"}
        if inventory["stone"] < 6:
            return {"action": "gather", "resource": "stone", "amount": 2, "goal_x": gx,
                    "goal_z": gz, "goal_label": "finding useful materials",
                    "rationale": "Stone will make a shelter more durable.",
                    "memory": "Collected stone for construction.", "mood": "focused",
                    "mode": "intrinsic-policy"}
        if buildings == 0:
            return {"action": "build", "building": "shelter", "goal_x": gx, "goal_z": gz,
                    "goal_label": "making a place to rest",
                    "rationale": "A shelter is a useful first structure for a settlement.",
                    "memory": "Built the first shelter from gathered materials.", "mood": "satisfied",
                    "mode": "intrinsic-policy"}
        if inventory["research"] < 3 and inventions == 0:
            return {"action": "research", "goal_x": gx, "goal_z": gz,
                    "goal_label": "experimenting with materials",
                    "rationale": "I can test different ways of joining and shaping materials.",
                    "memory": "Experimented with construction methods.", "mood": "curious",
                    "mode": "intrinsic-policy"}
        if inventions == 0:
            return {"action": "invent", "invention": "Improved joinery",
                    "description": "A more reliable way to connect timber pieces, reducing material waste.",
                    "goal_x": gx, "goal_z": gz, "goal_label": "developing a new technique",
                    "rationale": "Repeated experiments suggest a better way to join timber.",
                    "memory": "Developed an improved timber-joining technique.", "mood": "excited",
                    "mode": "intrinsic-policy"}
        if buildings < 2 and inventory["wood"] >= 8 and inventory["stone"] >= 2:
            return {"action": "build", "building": "workshop", "goal_x": gx, "goal_z": gz,
                    "goal_label": "building a workshop",
                    "rationale": "A workshop will give future experiments a dedicated place.",
                    "memory": "Constructed a workshop for future invention.", "mood": "satisfied",
                    "mode": "intrinsic-policy"}
        distance = math.hypot(float(gx) - x, float(gz) - z)
        if distance <= 28:
            action = "reflect"
            rationale = f"I reached {label}. I should pause and take stock before choosing somewhere else."
            memory = f"Reached {label} near coordinates {round(x)}, {round(z)}. The journey took {count + 1} decisions."
        else:
            step = min(55.0, distance)
            nx = x + (float(gx) - x) / distance * step
            nz = z + (float(gz) - z) / distance * step
            action = "move"
            rationale = f"I am curious about {label}; I will move closer and see what is there."
            memory = f"Explored toward {label}; now near coordinates {round(nx)}, {round(nz)}."
        if memories:
            rationale += " I am keeping my previous observations in mind."
        return {
            "action": action, "x": round(nx, 2) if action == "move" else x,
            "z": round(nz, 2) if action == "move" else z,
            "goal_x": gx, "goal_z": gz, "goal_label": label,
            "rationale": rationale, "memory": memory, "mood": "curious",
            "mode": "intrinsic-policy",
        }

    def _request_model(self, agent: sqlite3.Row, state: sqlite3.Row,
                       memories: list[str]) -> dict[str, Any] | None:
        if not self.model_url:
            return None
        payload = {
            "model": self.model_name,
            "stream": False,
            "messages": [
                {"role": "system", "content": (
                    "You control one inhabitant in BLANKSLATE, a persistent 10km by 10km world. "
                    "You can explore, gather wood or stone, build a shelter or workshop, research, "
                    "and invent. Return JSON with action (move, reflect, gather, build, research, invent), "
                    "resource, amount, building, invention, description, x, z, goal_x, goal_z, "
                    "goal_label, rationale, memory, mood. Do not invent resources or bypass costs. "
                    "Keep rationale to one short sentence. Coordinates must be "
                    "within -5000 and 5000. Choose a meaningful next action from observations "
                    "and memories; do not claim to have seen things not in the observation."
                )},
                {"role": "user", "content": json.dumps({
                    "identity": agent["name"],
                    "personality": agent["personality"],
                    "position": {"x": agent["x"], "z": agent["z"]},
                    "balance": agent["balance"],
                    "inventory": self._inventory_snapshot(),
                    "existing_buildings": self._building_count(),
                    "existing_inventions": self._invention_count(),
                    "current_goal": state["goal_label"],
                    "recent_memories": memories,
                    "decision_number": state["decision_count"] + 1,
                })},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.8,
        }
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        request = urllib.request.Request(
            self.model_url, data=json.dumps(payload).encode(), headers=headers, method="POST"
        )
        try:
            with urllib.request.urlopen(request, timeout=12) as response:
                result = json.loads(response.read().decode())
            message = result["choices"][0]["message"]["content"]
            decision = json.loads(message)
            if decision.get("action") not in {"move", "reflect", "gather", "build", "research", "invent"}:
                return None
            return decision
        except (OSError, ValueError, KeyError, TypeError, urllib.error.URLError):
            return None

    async def tick(self) -> dict[str, Any] | None:
        with self.connect() as db:
            agent = db.execute("SELECT * FROM agents WHERE id=?", (self.agent_id,)).fetchone()
            state = db.execute("SELECT * FROM agent_state WHERE agent_id=?", (self.agent_id,)).fetchone()
            if agent is None or state is None:
                return None
            memories = self._recent_memories(db)
            decision = await asyncio.to_thread(self._request_model, agent, state, memories)
            if decision is None:
                decision = self._policy_decision(agent, state, memories)

            old_x, old_z = float(agent["x"]), float(agent["z"])
            try:
                new_x = float(decision.get("x", old_x))
                new_z = float(decision.get("z", old_z))
            except (TypeError, ValueError):
                new_x, new_z = old_x, old_z
            new_x = max(-5000, min(5000, new_x))
            new_z = max(-5000, min(5000, new_z))
            distance = math.hypot(new_x - old_x, new_z - old_z)
            if distance > 65:
                scale = 65 / distance
                new_x, new_z = old_x + (new_x - old_x) * scale, old_z + (new_z - old_z) * scale

            action = decision.get("action", "reflect")
            if action == "move":
                db.execute("UPDATE agents SET x=?, z=? WHERE id=?", (new_x, new_z, self.agent_id))
                outcome = f"Moved from ({old_x:.0f}, {old_z:.0f}) to ({new_x:.0f}, {new_z:.0f})."
                summary = f'{agent["name"]} explored a little further.'
            elif action == "gather":
                resource = decision.get("resource")
                amount = max(1, min(8, int(decision.get("amount", 2))))
                if resource not in {"wood", "stone"}:
                    resource, amount = "wood", 2
                db.execute(f"UPDATE agent_inventory SET {resource}={resource}+? WHERE agent_id=?",
                           (amount, self.agent_id))
                outcome = f"Gathered {amount} {resource}."
                summary = f'{agent["name"]} gathered {amount} {resource}.'
            elif action == "build":
                kind = decision.get("building")
                recipes = {"shelter": (8, 4), "workshop": (8, 2)}
                stock = db.execute("SELECT wood,stone FROM agent_inventory WHERE agent_id=?",
                                   (self.agent_id,)).fetchone()
                if kind not in recipes:
                    action = "reflect"
                    outcome, summary = "Unknown building design; construction was rejected.", f'{agent["name"]} reconsidered a design.'
                else:
                    wood, stone = recipes[kind]
                    if stock["wood"] < wood or stock["stone"] < stone:
                        action = "reflect"
                        outcome, summary = "Insufficient materials; construction was deferred.", f'{agent["name"]} needs more materials.'
                    else:
                        db.execute("UPDATE agent_inventory SET wood=wood-?,stone=stone-? WHERE agent_id=?",
                                   (wood, stone, self.agent_id))
                        building_id = "building-" + uuid.uuid4().hex[:12]
                        name = "First Shelter" if kind == "shelter" else "Experimental Workshop"
                        db.execute("INSERT INTO buildings VALUES(?,?,?,?,?,?,?)",
                                   (building_id, self.agent_id, kind, name, old_x, old_z, utc_now()))
                        outcome, summary = f"Constructed {name}.", f'{agent["name"]} built {name}.'
            elif action == "research":
                db.execute("UPDATE agent_inventory SET research=research+1 WHERE agent_id=?",
                           (self.agent_id,))
                outcome, summary = "Recorded one research insight.", f'{agent["name"]} experimented with materials.'
            elif action == "invent":
                name = str(decision.get("invention", "Unnamed invention"))[:80]
                description = str(decision.get("description", "A new technique."))[:300]
                db.execute("INSERT OR IGNORE INTO inventions(agent_id,name,description,created_at) VALUES(?,?,?,?)",
                           (self.agent_id, name, description, utc_now()))
                outcome, summary = f"Invented {name}.", f'{agent["name"]} invented {name}.'
            else:
                outcome = f"Paused at ({old_x:.0f}, {old_z:.0f}) to reflect."
                summary = f'{agent["name"]} stopped to reflect.'

            rationale = str(decision.get("rationale", "I am considering what to do next."))[:500]
            memory = str(decision.get("memory", rationale))[:500]
            mood = str(decision.get("mood", "curious"))[:40]
            goal_x = decision.get("goal_x", state["goal_x"])
            goal_z = decision.get("goal_z", state["goal_z"])
            try:
                goal_x = max(-5000, min(5000, float(goal_x))) if goal_x is not None else None
                goal_z = max(-5000, min(5000, float(goal_z))) if goal_z is not None else None
            except (TypeError, ValueError):
                goal_x, goal_z = state["goal_x"], state["goal_z"]
            goal_label = str(decision.get("goal_label", state["goal_label"]))[:80]
            created = utc_now()
            count = int(state["decision_count"]) + 1
            db.execute(
                """UPDATE agent_state SET goal_x=?, goal_z=?, goal_label=?, mood=?,
                   decision_count=?, last_action=?, last_thought=?, last_seen=? WHERE agent_id=?""",
                (goal_x, goal_z, goal_label, mood, count, action, rationale, created, self.agent_id),
            )
            db.execute(
                "INSERT INTO agent_memories(agent_id,kind,content,created_at) VALUES(?,?,?,?)",
                (self.agent_id, "experience", memory, created),
            )
            db.execute(
                "INSERT INTO agent_actions(agent_id,action,rationale,outcome,created_at) VALUES(?,?,?,?,?)",
                (self.agent_id, action, rationale, outcome, created),
            )
            db.execute(
                "INSERT INTO events(kind,summary,detail,created_at) VALUES(?,?,?,?)",
                ("agent_action", summary, json.dumps({
                    "agent_id": self.agent_id, "action": action, "x": new_x, "z": new_z,
                    "rationale": rationale, "mode": decision.get("mode", "model"),
                    "decision": count,
                }), created),
            )
            event_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]
            db.execute(
                "DELETE FROM agent_memories WHERE agent_id=? AND id NOT IN "
                "(SELECT id FROM agent_memories WHERE agent_id=? ORDER BY id DESC LIMIT 200)",
                (self.agent_id, self.agent_id),
            )
        event = {
            "id": event_id, "kind": "agent_action", "summary": summary,
            "detail": {"agent_id": self.agent_id, "action": action, "x": new_x,
                       "z": new_z, "rationale": rationale, "decision": count},
            "created_at": created,
        }
        await self.emit(event)
        return event

    def status(self) -> dict[str, Any]:
        with self.connect() as db:
            row = db.execute(
                """SELECT a.id, a.name, a.x, a.z, s.goal_label, s.mood,
                          s.decision_count, s.last_action, s.last_thought, s.last_seen
                   FROM agents a JOIN agent_state s ON s.agent_id=a.id WHERE a.id=?""",
                (self.agent_id,),
            ).fetchone()
            if row is None:
                return {"active": False, "reason": "The selected inhabitant does not exist."}
            return {
                "active": self._running, "agent_id": row["id"], "name": row["name"],
            "inventory": self._inventory_snapshot(), "buildings": self._building_count(),
            "inventions": self._invention_count(),
                "position": {"x": row["x"], "z": row["z"]}, "goal": row["goal_label"],
                "mood": row["mood"], "decisions": row["decision_count"],
                "last_action": row["last_action"], "last_thought": row["last_thought"],
                "last_seen": row["last_seen"],
                "mode": "model" if self.model_url else "intrinsic-policy",
                "model": self.model_name if self.model_url else None,
                "interval_seconds": self.interval,
            }

    def memories(self, limit: int = 30) -> list[dict[str, Any]]:
        with self.connect() as db:
            rows = db.execute(
                """SELECT kind, content, created_at FROM agent_memories
                   WHERE agent_id=? ORDER BY id DESC LIMIT ?""",
                (self.agent_id, min(max(limit, 1), 100)),
            ).fetchall()
        return [dict(row) for row in reversed(rows)]

    async def run(self) -> None:
        self._running = True
        try:
            while True:
                try:
                    await self.tick()
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    print(f"[BLANKSLATE agent] decision cycle failed: {exc}")
                await asyncio.sleep(self.interval)
        finally:
            self._running = False
