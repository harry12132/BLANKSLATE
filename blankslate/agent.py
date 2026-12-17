from __future__ import annotations

import re
import threading
import time
from pathlib import Path
from typing import Any

from .brain import OllamaBrain
from .config import Settings
from .sandbox import CodeSandbox
from .store import Store
from .world import World


class Agent:
    def __init__(self, settings: Settings, store: Store):
        self.settings = settings
        self.store = store
        self.world = World(store, settings.world_size_m)
        self.brain = OllamaBrain(settings.ollama_url, settings.model)
        self.workspace = settings.data_dir / "agent_workspace"
        self.sandbox = CodeSandbox(settings, self.workspace)
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self.last_error: str | None = None
        self.last_action: dict[str, Any] | None = None

    @property
    def running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def start(self) -> bool:
        with self._lock:
            if self.running:
                return False
            self._stop.clear()
            self._thread = threading.Thread(target=self._loop, name="blankslate-agent", daemon=True)
            self._thread.start()
            self.store.event("system", "Continuous process started", {"model": self.settings.model})
            self.store.set_world("agent_status", "running")
            return True

    def stop(self) -> None:
        self._stop.set()
        self.store.set_world("agent_status", "stopping")

    def _loop(self) -> None:
        while not self._stop.is_set():
            started = time.monotonic()
            try:
                world_state = self.store.get_world()
                observation = self.world.observe()
                observation["position"] = world_state["position"]
                observation["recent_activity"] = []
                for event in self.store.events(8):
                    detail = dict(event["detail"])
                    if isinstance(detail.get("output"), str):
                        detail["output"] = detail["output"][-700:]
                    if isinstance(detail.get("content"), str):
                        detail["content"] = detail["content"][-400:]
                    observation["recent_activity"].append({
                        "kind": event["kind"],
                        "summary": event["summary"],
                        "detail": detail,
                    })
                memories = self.store.memories(30)
                action = self.brain.decide(observation, memories)
                self.last_action = action
                self.last_error = None
                self._apply(action)
            except Exception as exc:
                self.last_error = str(exc)
                self.store.event("error", "Decision cycle failed", {"error": self.last_error})
            elapsed = time.monotonic() - started
            self._stop.wait(max(1.0, self.settings.tick_seconds - elapsed))
        self.store.set_world("agent_status", "stopped")
        self.store.event("system", "Continuous process stopped")

    def _apply(self, action: dict[str, Any]) -> None:
        kind = str(action.get("action", "")).strip().lower()
        if kind == "observe":
            result = self.world.observe(action.get("x"), action.get("y"))
            self.store.event("observation", "Agent observed its surroundings", result)
        elif kind == "move":
            position = self.world.move(float(action["x"]), float(action["y"]))
            self.store.event("movement", "Viewpoint moved", position)
        elif kind == "draw":
            geometry = action.get("geometry")
            if not isinstance(geometry, dict):
                raise ValueError("draw requires a geometry object")
            result = self.world.draw(geometry)
            self.store.event("geometry", f"Created geometry #{result['id']}", result)
        elif kind == "write_code":
            filename = str(action.get("filename", ""))
            if not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}\.py", filename):
                raise ValueError("Filename must be a simple Python filename ending in .py")
            code = str(action.get("code", ""))
            if len(code) > 12000:
                raise ValueError("Code exceeds the 12,000 character limit")
            path = self.workspace / filename
            path.write_text(code, encoding="utf-8")
            self.store.event("code", f"Created {filename}", {
                "filename": filename,
                "reason": str(action.get("reason", ""))[:500],
                "characters": len(code),
            })
        elif kind == "run_code":
            filename = str(action.get("filename", ""))
            result = self.sandbox.run(filename)
            self.store.event("execution", f"Executed {filename}", {
                "filename": filename, **result,
            })
        elif kind == "remember":
            content = str(action.get("content", "")).strip()
            if not content:
                raise ValueError("Memory cannot be empty")
            self.store.remember(content)
            self.store.event("memory", "Agent recorded a memory", {"content": content[:500]})
        elif kind == "wait":
            seconds = max(1, min(300, int(action.get("seconds", 10))))
            self.store.event("decision", "Agent chose to wait", {
                "seconds": seconds, "reason": str(action.get("reason", ""))[:500],
            })
            self._stop.wait(seconds)
        else:
            raise ValueError(f"Unknown action: {kind or '(missing)'}")
        self.store.event("decision", f"Chosen action: {kind}", action)

    def status(self) -> dict[str, Any]:
        return {
            **self.store.status(self.running, self.settings.model),
            "docker_available": self.sandbox.available,
            "last_error": self.last_error,
            "last_action": self.last_action,
        }
