from pathlib import Path

import pytest

from blankslate.store import Store
from blankslate.world import World


def test_world_is_10000m_square_and_empty(tmp_path: Path):
    world = World(Store(tmp_path / "state.sqlite3"), 10_000)
    observed = world.observe()
    assert observed["world_bounds_m"] == {"x": [0, 10_000], "y": [0, 10_000]}
    assert observed["nearby_detected_entities"] == []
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
