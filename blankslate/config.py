from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def load_env_file(path: Path = ROOT / ".env") -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass(frozen=True)
class Settings:
    model: str = "qwen3:4b"
    ollama_url: str = "http://127.0.0.1:11434"
    host: str = "127.0.0.1"
    port: int = 8765
    tick_seconds: float = 8.0
    max_code_seconds: int = 8
    world_size_m: int = 10_000
    data_dir: Path = ROOT / "data"

    @classmethod
    def from_env(cls) -> "Settings":
        load_env_file()
        return cls(
            model=os.getenv("BLANKSLATE_MODEL", "qwen3:4b"),
            ollama_url=os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/"),
            host=os.getenv("BLANKSLATE_HOST", "127.0.0.1"),
            port=int(os.getenv("BLANKSLATE_PORT", "8765")),
            tick_seconds=max(2.0, float(os.getenv("BLANKSLATE_TICK_SECONDS", "8"))),
            max_code_seconds=max(1, min(30, int(os.getenv("BLANKSLATE_MAX_CODE_SECONDS", "8")))),
        )
