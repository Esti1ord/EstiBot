import ast
from dataclasses import FrozenInstanceError
from datetime import date
from pathlib import Path

import pytest

from qq_hermes_bridge.search import contracts, policy


def test_policy_module_is_pure_and_intents_are_frozen_and_repr_safe():
    source = Path(policy.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    imported.update(
        node.module or ""
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
    )
    assert not any(
        name.startswith((
            "qq_hermes_bridge.runtime",
            "qq_hermes_bridge.search_service",
            "qq_hermes_bridge.search_provider",
        ))
        for name in imported
    )

    intent = contracts.SearchIntent("search", "unknown", "2026 MSI决赛对阵")
    assert isinstance(intent, contracts.SearchIntent)
    assert "MSI" not in repr(intent)
    with pytest.raises(FrozenInstanceError):
        intent.subject = "changed"


def test_sanitize_and_normalize_model_query_strip_qq_private_prefixes():
    private_prefix = ("[CQ:at,qq=3975680980] QQ: 123456789 群号 975805598 " * 12)
    raw = private_prefix + "搜一下2026英雄联盟MSI决赛对阵"

    sanitized = policy.sanitize_search_query(raw)
    normalized = policy.normalize_model_query(raw)

    assert len(private_prefix) > 200
    assert sanitized == "搜一下2026英雄联盟MSI决赛对阵"
    assert len(sanitized) <= 200
    assert "CQ:" not in normalized
    assert all(value not in sanitized for value in ("CQ:", "3975680980", "123456789", "975805598"))


def test_source_request_matching_preserves_income_source_false_positive_boundary():
    assert policy.explicit_source_requested("这个消息的信息来源是什么？") is True
    assert policy.explicit_source_requested("你这是从哪查到的？") is True
    assert policy.explicit_source_requested("这家公司的收入来源有哪些？") is False
    assert policy.explicit_source_requested("[CQ:reply,text=给我来源]普通问题") is False
    assert policy.explicit_source_requested({"message": "给我来源"}) is False


def test_normalize_timezone_name_rejects_invalid_zone():
    assert policy.normalize_timezone_name("UTC") == "UTC"
    assert policy.normalize_timezone_name("not/a-zone") == "Asia/Shanghai"


def test_subject_memory_isolated_bounded_and_uses_injected_operational_calendar():
    now = [10.0]
    memory = policy.SearchSubjectMemory(
        ttl_seconds=5.0,
        max_entries=2,
        now_fn=lambda: now[0],
        today_fn=lambda: date(2026, 7, 13),
    )

    assert memory.remember(1, 2, "搜一下2026英雄联盟MSI决赛对阵") is True
    assert memory.resolve(1, 2, "今天的呢") == (
        "搜一下2026英雄联盟MSI决赛对阵 2026-07-13", True,
    )
    assert memory.resolve(1, 3, "今天的呢") == ("今天的呢", False)
    assert memory.resolve(2, 2, "今天的呢") == ("今天的呢", False)

    assert memory.remember(1, 3, "搜一下Project最新官宣") is True
    assert memory.remember(1, 4, "搜一下Python最新版本") is True
    assert memory.resolve(1, 2, "今天的呢") == ("今天的呢", False)

    now[0] = 20.0
    assert memory.resolve(1, 4, "今天的呢") == ("今天的呢", False)


def test_subject_memory_calendar_failure_never_falls_back_to_host_date():
    memory = policy.SearchSubjectMemory(
        today_fn=lambda: (_ for _ in ()).throw(RuntimeError("host detail")),
    )
    assert memory.remember(1, 2, "搜一下2026英雄联盟MSI决赛对阵") is True

    resolved, inherited = memory.resolve(1, 2, "今天的呢")

    assert inherited is True
    assert resolved == "搜一下2026英雄联盟MSI决赛对阵 最新"


def test_model_owned_subject_memory_keeps_short_public_questions():
    memory = policy.SearchSubjectMemory(today_fn=lambda: date(2026, 9, 23))

    assert memory.remember(975, 42, "6sol上线没")
    assert memory.resolve(975, 42, "你再查查呢") == ("6sol上线没 最新", True)
    assert memory.resolve(975, 42, "esti，核实一下？") == ("6sol上线没 最新", True)
    assert memory.remember(975, 42, "你再查查呢") is False
    assert memory.resolve(975, 42, "再搜搜") == ("6sol上线没 最新", True)


def test_model_owned_subject_memory_expires_and_never_crosses_group_or_user():
    now = [10.0]
    memory = policy.SearchSubjectMemory(ttl_seconds=5, now_fn=lambda: now[0])
    assert memory.remember(975, 42, "6sol和6astra计费对比")
    assert memory.resolve(976, 42, "再查查") == ("再查查", False)
    assert memory.resolve(975, 43, "再查查") == ("再查查", False)
    assert memory.resolve(975, 42, "再查查")[1]
    now[0] = 16.0
    assert memory.resolve(975, 42, "再查查") == ("再查查", False)
