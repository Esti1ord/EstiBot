"""Invented native history; recovery must never replay conversation handlers."""
import asyncio
import json
from datetime import datetime

import pytest
from fastapi import HTTPException

from qq_hermes_bridge import chat_archive, history_query, history_recovery
from test_admin_routes import load_bridge_module, FakeRequest

AFTER = "2026-10-15T12:07:26+08:00"
BEFORE = "2026-10-15T12:27:00+08:00"
START = datetime.fromisoformat(AFTER).timestamp()


def message(mid=1, offset=10, user=7, group=123):
    return {"message_type": "group", "post_type": "message", "self_id": 999,
            "group_id": group, "user_id": user, "time": START + offset,
            "message_id": mid, "sender": {"nickname": "甲"},
            "message": [{"type": "text", "data": {"text": "待补录的原话"}}]}


def setup(tmp_path):
    config = chat_archive.config_from_values("true", "both", str(tmp_path / "archive"), "12000")
    return chat_archive.ChatArchive(config)


def response(*messages):
    return {"status": "ok", "data": {"messages": list(messages)}}


def run(archive, call, **kwargs):
    return asyncio.run(history_recovery.recover(archive, call, group_id=123,
        bot_id=999, after=AFTER, before=BEFORE, **kwargs))


def test_recover_preserves_original_times_signed_ids_and_outbound_direction(tmp_path):
    archive = setup(tmp_path)
    async def call(action, params):
        assert action == "get_group_msg_history"
        assert params["disable_get_url"] is True and params["parse_mult_msg"] is False
        assert params["reverse_order"] is True
        return response(message(-123), message(2, 20, user=999), message(3, -100), message(4, 3600))
    result = run(archive, call)
    assert result["stored"] == 2 and result["coverage"] == "start_reached"
    rows = [json.loads(line) for p in archive.config.root.rglob("*.jsonl") for line in p.read_text().splitlines()]
    assert [r["direction"] for r in rows] == ["inbound", "outbound"]
    assert [r["message_id"] for r in rows] == ["-123", "2"]
    assert datetime.fromisoformat(rows[0]["ts"]).timestamp() == START + 10
    assert run(archive, call)["skipped"] == 2
    assert len(next(archive.config.root.rglob("*.txt")).read_text().splitlines()) == 2
    index = history_query.HistoryIndex(archive.config, 123)
    assert index.update()["status"] == "ok"


def test_pagination_overlaps_exclusions_and_failure_preserve_partial_results(tmp_path):
    archive = setup(tmp_path)
    calls = []
    async def call(action, params):
        calls.append(params["message_seq"])
        assert params["reverse_order"] is True  # Native false means newer, true means older.
        if len(calls) == 1:
            return response(message(4, 40), message(3, 30))
        if len(calls) == 2:
            return response(message(3, 30), message(2, 20))
        return {"status": "failed"}
    result = run(archive, call, excluded=lambda mid: mid == "2")
    assert calls == ["", "3", "2"]
    assert result["stored"] == 2 and result["excluded"] == 1
    assert result["coverage"] == "source_unavailable"


@pytest.mark.parametrize("bad", [message(group=124), {**message(), "message_type": "private"},
    {**message(), "time": None}, {**message(), "message_id": False}])
def test_mixed_or_unverifiable_sources_are_rejected(tmp_path, bad):
    archive = setup(tmp_path)
    async def call(*args):
        return response(message(1), bad)
    assert run(archive, call)["coverage"] == "invalid_response"
    assert not archive.config.root.exists()


def test_stalled_and_bounded_history_never_spin(tmp_path):
    archive = setup(tmp_path)
    async def call(*args):
        return response(message(2))
    assert run(archive, call)["coverage"] == "stalled"
    assert run(archive, call, max_pages=1)["coverage"] == "page_limit"


def test_same_second_cursor_uses_real_sequence_not_hashed_short_id(tmp_path):
    archive = setup(tmp_path)
    cursors = []
    async def call(action, params):
        cursors.append(params["message_seq"])
        if len(cursors) == 1:
            return response({**message(1), "real_seq": "102"},
                            {**message(101), "real_seq": "101"})
        assert params["message_seq"] == "101"
        return response(message(90, -10))
    result = run(archive, call)
    assert result["stored"] == 2 and result["coverage"] == "start_reached"


@pytest.mark.parametrize("change", [{"time": None}, {"time": float("nan")}, {"time": True},
                                    {"message_id": None}, {"user_id": None}])
def test_history_requires_real_original_time_author_and_id(tmp_path, change):
    archive = setup(tmp_path)
    assert archive.archive_history({**message(), **change}, bot_id=999) == "invalid"
    assert not archive.config.root.exists()


def test_admin_recovery_uses_archive_only_and_checks_existing_access(monkeypatch, tmp_path):
    bridge = load_bridge_module()
    archive = setup(tmp_path)
    monkeypatch.setattr(bridge, "CHAT_ARCHIVE_SERVICE", archive)
    monkeypatch.setattr(bridge, "CHAT_ARCHIVE_CONFIG", archive.config)
    monkeypatch.setattr(bridge, "ONEBOT_REVERSE_WS_ENABLED", True)
    monkeypatch.setattr(bridge, "BOT_QQ", "999")
    monkeypatch.setattr(bridge.ONEBOT_REVERSE_WS, "status", lambda: {"connected": True})
    async def call(action, params, timeout):
        return response(message(), message(2, -50))
    monkeypatch.setattr(bridge.ONEBOT_REVERSE_WS, "call", call)
    class Repo:
        def history_excluded_turn_keys(self):
            return frozenset()
    class Service:
        def repository_for_group(self, gid):
            assert gid == 123
            return Repo()
        def opaque_key(self, *args):
            return "invented"
    monkeypatch.setattr(bridge, "episodic_memory_service_runtime", lambda: Service())
    def forbidden(*args, **kwargs):
        raise AssertionError("must not replay events or call models")
    monkeypatch.setattr(bridge, "process_onebot_event", forbidden)
    monkeypatch.setattr(bridge, "run_text_http_result", forbidden)
    warmed = []
    monkeypatch.setattr(bridge, "schedule_history_index", warmed.append)
    payload = bridge.AdminHistoryRecoveryRequest(group_id=123, after=AFTER, before=BEFORE)
    result = asyncio.run(bridge.admin_history_recover(FakeRequest(), payload))
    assert result["stored"] == 1 and warmed == [123]
    assert not bridge._history_recovery_groups
    with pytest.raises(HTTPException):
        asyncio.run(bridge.admin_history_recover(FakeRequest(host="198.51.100.2"), payload))
    payload.after = "2026-10-15"
    with pytest.raises(HTTPException) as e:
        asyncio.run(bridge.admin_history_recover(FakeRequest(), payload))
    assert e.value.status_code == 400
