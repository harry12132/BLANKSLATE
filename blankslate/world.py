from __future__ import annotations

import math
from typing import Any

from .store import Store


class World:
    """A fixed, flat coordinate plane. No objects or resources are pre-populated."""

    def __init__(self, store: Store, size_m: int):
        self.store = store
        self.size_m = size_m

    def observe(self, x: float | None = None, y: float | None = None) -> dict[str, Any]:
        position = self.store.get_world()["position"]
        x = position["x"] if x is None else float(x)
        y = position["y"] if y is None else float(y)
        self._check(x, y)
        return {
            "coordinates_m": {"x": x, "y": y},
            "world_bounds_m": {"x": [0, self.size_m], "y": [0, self.size_m]},
            "local_measurements": {
                "surface_height_m": 0,
                "surface_gradient": [0, 0],
            },
            "nearby_detected_entities": [],
        }

    def move(self, x: float, y: float) -> dict[str, float]:
        self._check(float(x), float(y))
        position = {"x": float(x), "y": float(y)}
        self.store.set_world("position", position)
        return position

    def _check(self, x: float, y: float) -> None:
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError("Coordinates must be finite numbers")
        if not (0 <= x <= self.size_m and 0 <= y <= self.size_m):
            raise ValueError("Coordinates are outside the fixed world boundary")
