from pathlib import Path

import pytest

from blankslate.store import Store
from blankslate.world import World


def test_world_is_10000m_square_and_empty(tmp_path: Path):
    world = World(Store(tmp_path / "state.sqlite3"), 10_000)
    observed = world.observe()
    assert observed["world_bounds_m"] == {"x": [0, 10_000], "y": [0, 10_000]}
    assert observed["nearby_geometry"] == []
    assert observed["local_measurements"]["surface_height_m"] == 0


def test_move_within_bounds(tmp_path: Path):
    world = World(Store(tmp_path / "state.sqlite3"), 10_000)
    assert world.move(125, 9000) == {"x": 125.0, "y": 9000.0}


@pytest.mark.parametrize("x,y", [(-1, 0), (0, 10001), (float("inf"), 1)])
def test_world_rejects_invalid_coordinates(tmp_path: Path, x: float, y: float):
    world = World(Store(tmp_path / "state.sqlite3"), 10_000)
    with pytest.raises(ValueError):
        world.move(x, y)


def test_world_boundary_is_immutable(tmp_path: Path):
    store = Store(tmp_path / "state.sqlite3")
    with pytest.raises(ValueError):
        store.set_world("world_size_m", 1)


def test_agent_can_create_persistent_geometry(tmp_path: Path):
    store = Store(tmp_path / "state.sqlite3")
    world = World(store, 10_000)
    created = world.draw({
        "kind": "polygon",
        "points": [[100, 100], [200, 100], [150, 200]],
    })
    assert created["data"]["kind"] == "polygon"
    assert store.geometry()[0]["id"] == created["id"]
    assert world.observe(150, 150)["nearby_geometry"][0]["id"] == created["id"]


def test_geometry_cannot_escape_world(tmp_path: Path):
    world = World(Store(tmp_path / "state.sqlite3"), 10_000)
    with pytest.raises(ValueError):
        world.draw({"kind": "point", "x": 10001, "y": 10})


def test_geometry_has_no_unbounded_polygon(tmp_path: Path):
    world = World(Store(tmp_path / "state.sqlite3"), 10_000)
    points = [[100 + i, 100] for i in range(129)]
    with pytest.raises(ValueError):
        world.draw({"kind": "polygon", "points": points})


def test_circle_must_fit_inside_world(tmp_path: Path):
    world = World(Store(tmp_path / "state.sqlite3"), 10_000)
    with pytest.raises(ValueError):
        world.draw({"kind": "circle", "x": 100, "y": 100, "radius_m": 200})
