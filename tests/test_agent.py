from pathlib import Path

from blankslate.agent import Agent
from blankslate.config import Settings
from blankslate.store import Store


def test_agent_can_record_memory_without_starting_model(tmp_path: Path):
    settings = Settings(data_dir=tmp_path, tick_seconds=2)
    store = Store(tmp_path / "state.sqlite3")
    agent = Agent(settings, store)
    agent._apply({"action": "remember", "content": "A first recorded observation."})
    assert store.memories()[0]["content"] == "A first recorded observation."
