from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any


SYSTEM_PROMPT = """You are the decision process running inside BLANKSLATE.

You have a bounded environment and a small set of actions. You are not assigned a goal, role, personality, name, or desired outcome. You may investigate, experiment, create programs, move, record a memory, wait, or choose any other available action. You are also free to do nothing.

Do not assume that the environment contains anything beyond what observations show. Do not assume that you must build a civilisation or achieve progress. Decide each action yourself. You may choose to wait.

Your available actions are represented by JSON:
{"action":"observe"}
{"action":"observe","x":5000,"y":5000}
{"action":"move","x":5000,"y":5000}
{"action":"draw","geometry":{"kind":"polygon","points":[[4900,4900],[5100,4900],[5000,5100]]}}
{"action":"write_code","filename":"experiment.py","code":"print(1 + 1)","reason":"..."}
{"action":"run_code","filename":"experiment.py"}
{"action":"remember","content":"..."}
{"action":"wait","seconds":10,"reason":"..."}

Coordinates are metres in a fixed 10,000 m by 10,000 m plane. The plane is initially flat and contains no geometry. You have a single viewpoint. You may add generic geometric primitives (points, lines, polygons, circles) at coordinates you choose; these primitives have no predefined meaning. Python files you create are stored in your private workspace and can be executed in a network-disabled Docker container with resource limits. You cannot access the host computer, the internet, secrets, or the immutable world rules.

Return exactly one JSON object per turn. Keep any reasoning concise. Do not put markdown fences around the JSON. Your response is an action you choose, not a response to a human.
"""


class OllamaBrain:
    def __init__(self, base_url: str, model: str):
        self.base_url = base_url
        self.model = model

    def decide(self, observation: dict[str, Any], memories: list[dict[str, Any]]) -> dict[str, Any]:
        prompt = {
            "observation": observation,
            "memories": [m["content"][-400:] for m in memories[-10:]],
            "instruction": "Choose your next action. Return one JSON object.",
        }
        payload = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.8, "num_ctx": 4096},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": json.dumps(prompt)},
            ],
        }
        request = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                result = json.loads(response.read())
            content = result.get("message", {}).get("content", "")
            action = json.loads(content)
            if not isinstance(action, dict) or "action" not in action:
                raise ValueError("Model response did not contain an action object")
            return action
        except (urllib.error.URLError, TimeoutError) as exc:
            raise RuntimeError(f"Cannot reach Ollama at {self.base_url}: {exc}") from exc
        except (json.JSONDecodeError, ValueError) as exc:
            raise RuntimeError(f"Invalid model response: {exc}") from exc
