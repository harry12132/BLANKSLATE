from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from .config import Settings


class CodeSandbox:
    """Runs generated Python in a constrained, network-isolated Docker container."""

    def __init__(self, settings: Settings, workspace: Path):
        self.settings = settings
        self.workspace = workspace
        self.workspace.mkdir(parents=True, exist_ok=True)

    @property
    def available(self) -> bool:
        return shutil.which("docker") is not None

    def run(self, filename: str) -> dict[str, object]:
        if not self.available:
            return {
                "ok": False,
                "output": "Docker is not installed or not on PATH. Code execution is disabled.",
            }

        name = Path(filename).name
        if name != filename or not name.endswith(".py"):
            return {"ok": False, "output": "Only a Python file in the agent workspace can be run."}
        target = self.workspace / name
        if not target.is_file() or target.is_symlink():
            return {"ok": False, "output": f"File not found or not a regular file: {name}"}

        command = [
            "docker", "run", "--rm",
            "--network", "none",
            "--memory", "256m",
            "--cpus", "0.5",
            "--pids-limit", "32",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--user", "65534:65534",
            "--read-only",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
            "--mount", f"type=bind,src={self.workspace.resolve()},dst=/workspace,readonly",
            "--workdir", "/workspace",
            "python:3.12-slim",
            "python", "-I", "-B", name,
        ]
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=self.settings.max_code_seconds,
                check=False,
            )
            output = (result.stdout + result.stderr)[-12000:]
            return {"ok": result.returncode == 0, "exit_code": result.returncode, "output": output}
        except subprocess.TimeoutExpired:
            return {"ok": False, "output": "Execution stopped: time limit exceeded."}
        except OSError as exc:
            return {"ok": False, "output": f"Sandbox error: {exc}"}
