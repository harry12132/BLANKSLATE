from __future__ import annotations

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from .agent import Agent
from .config import Settings
from .store import Store


STATIC = Path(__file__).parent / "static"


class Handler(BaseHTTPRequestHandler):
    agent: Agent
    store: Store

    def log_message(self, format: str, *args) -> None:
        return

    def _json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/status":
            payload = self.agent.status()
            payload["recent_events"] = self.store.events(80)
            payload["memories"] = self.store.memories(30)
            payload["geometry"] = self.store.geometry(1000)
            return self._json(payload)
        if path == "/":
            target = STATIC / "index.html"
        elif path in {"/style.css", "/app.js"}:
            target = STATIC / path.lstrip("/")
        else:
            return self._json({"error": "Not found"}, 404)
        if not target.is_file():
            return self._json({"error": "Asset missing"}, 404)
        body = target.read_bytes()
        content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length", "0"))
        if length > 1024:
            return self._json({"error": "Request too large"}, 413)
        try:
            json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._json({"error": "Invalid JSON"}, 400)
        if path == "/api/start":
            started = self.agent.start()
            return self._json({"ok": True, "started": started})
        if path == "/api/stop":
            self.agent.stop()
            return self._json({"ok": True})
        return self._json({"error": "Not found"}, 404)


def serve(settings: Settings) -> None:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    store = Store(settings.data_dir / "blankslate.sqlite3")
    agent = Agent(settings, store)
    handler = type("BoundHandler", (Handler,), {"agent": agent, "store": store})
    server = ThreadingHTTPServer((settings.host, settings.port), handler)
    server.daemon_threads = True
    print(f"BLANKSLATE observer: http://{settings.host}:{settings.port}")
    print(f"Model: {settings.model} | World: 10,000 hectares")
    print("The agent starts automatically. Press Ctrl+C to stop the experiment.")
    agent.start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        agent.stop()
        server.server_close()
