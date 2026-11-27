"""Hold strong references: GC must not be responsible for closing databases."""
import sqlite3

import pytest

from qq_hermes_bridge import model_usage
from test_model_usage import payload


@pytest.fixture
def connections(monkeypatch):
    opened = []
    connect = sqlite3.connect
    class Tracked(sqlite3.Connection):
        closed = False
        def close(self):
            self.closed = True
            super().close()
    def tracked(*args, **kwargs):
        c = connect(*args, **kwargs, factory=Tracked)
        opened.append(c)
        return c
    monkeypatch.setattr(sqlite3, "connect", tracked)
    yield opened
    for c in opened:
        c.close()


def test_usage_write_commits_and_all_reads_close(tmp_path, connections):
    model_usage.configure(tmp_path / "usage.sqlite3")
    try:
        event = model_usage.record(payload(), base_url="https://example.invalid/v1", model="test")
        assert model_usage.report()["calls"] == 1
        model_usage.route_observations([event["model_route_hash"]])
        assert len(connections) == 3 and all(c.closed for c in connections)
    finally:
        model_usage.configure(None)


def test_usage_read_failure_closes_connection(tmp_path, connections):
    path = tmp_path / "empty.sqlite3"
    path.touch()
    model_usage.configure(path)
    try:
        assert model_usage.route_observations(["route"])["ledger_unavailable"]
        assert len(connections) == 1 and connections[0].closed
    finally:
        model_usage.configure(None)
