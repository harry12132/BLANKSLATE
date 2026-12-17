from __future__ import annotations

import math
import re
from typing import Any

from .store import Store


class World:
    """A fixed, flat coordinate plane with generic geometry primitives."""

    def __init__(self, store: Store, size_m: int):
        self.store = store
        self.size_m = size_m

    def observe(self, x: float | None = None, y: float | None = None) -> dict[str, Any]:
        position = self.store.get_world()["position"]
        x = position["x"] if x is None else float(x)
        y = position["y"] if y is None else float(y)
        self._check(x, y)
        nearby = []
        for item in self.store.geometry(10000):
            points = item.get("points")
            if points:
                center_x = sum(p[0] for p in points) / len(points)
                center_y = sum(p[1] for p in points) / len(points)
            else:
                center_x, center_y = item.get("x", 0), item.get("y", 0)
            if math.hypot(center_x - x, center_y - y) <= 1000:
                nearby.append(item)
            if len(nearby) >= 100:
                break
        return {
            "coordinates_m": {"x": x, "y": y},
            "world_bounds_m": {"x": [0, self.size_m], "y": [0, self.size_m]},
            "local_measurements": {
                "surface_height_m": 0,
                "surface_gradient": [0, 0],
            },
            "nearby_geometry": nearby,
        }

    def move(self, x: float, y: float) -> dict[str, float]:
        self._check(float(x), float(y))
        position = {"x": float(x), "y": float(y)}
        self.store.set_world("position", position)
        return position

    def draw(self, geometry: dict[str, Any]) -> dict[str, Any]:
        kind = geometry.get("kind")
        allowed = {"point", "line", "polygon", "circle"}
        if kind not in allowed:
            raise ValueError(f"Geometry kind must be one of: {', '.join(sorted(allowed))}")

        result: dict[str, Any] = {"kind": kind}
        if kind == "point":
            x, y = self._coordinate(geometry.get("x"), geometry.get("y"))
            result.update({"x": x, "y": y})
        elif kind in {"line", "polygon"}:
            points = geometry.get("points")
            minimum = 2 if kind == "line" else 3
            if not isinstance(points, list) or not minimum <= len(points) <= 128:
                raise ValueError(f"{kind} requires {minimum} to 128 coordinate pairs")
            checked = []
            for pair in points:
                if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                    raise ValueError("Each point must be an [x, y] pair")
                checked.append(list(self._coordinate(pair[0], pair[1])))
            result["points"] = checked
        elif kind == "circle":
            x, y = self._coordinate(geometry.get("x"), geometry.get("y"))
            radius = float(geometry.get("radius_m", 0))
            if not math.isfinite(radius) or not 0 < radius <= 1000:
                raise ValueError("Circle radius must be between 0 and 1,000 metres")
            if x - radius < 0 or x + radius > self.size_m or y - radius < 0 or y + radius > self.size_m:
                raise ValueError("Circle must fit inside the fixed world boundary")
            result.update({"x": x, "y": y, "radius_m": radius})

        color = geometry.get("color")
        if color is not None:
            if not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
                raise ValueError("Color must be a six-digit hex value")
            result["color"] = color

        return self.store.add_geometry(result)

    def _coordinate(self, x: Any, y: Any) -> tuple[float, float]:
        x, y = float(x), float(y)
        self._check(x, y)
        return x, y

    def _check(self, x: float, y: float) -> None:
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError("Coordinates must be finite numbers")
        if not (0 <= x <= self.size_m and 0 <= y <= self.size_m):
            raise ValueError("Coordinates are outside the fixed world boundary")
