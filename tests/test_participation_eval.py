import copy
import inspect
import json
from pathlib import Path

from qq_hermes_bridge import participation
from qq_hermes_bridge import participation_eval as pe


FIXTURE = Path(__file__).parent / "fixtures" / "participation_ablation_baseline.json"


def payload():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_authoritative_fixture_runs_all_baselines_and_ablations_offline():
    result = pe.evaluate_file(FIXTURE)

    assert result["case_count"] == 43
    assert result["arm_count"] == len(pe.SCHEMA_ARMS[pe.SCHEMA_VERSION])
    assert result["external_calls"] == 0
    assert result["calibration_metrics_available"] is False
    assert result["failures"] == []
    assert set(result["arms"]) == set(pe.SCHEMA_ARMS[pe.SCHEMA_VERSION])
    assert participation.AblationArm.A5_SOCIAL_ROLE.value not in result["arms"]
    assert result["arms"]["b0_always_silent"]["recall"] == 0.0
    assert result["arms"]["b1_always_speak"]["recall"] == 1.0
    assert (
        result["arms"]["a4_agent_state"]["high_risk_false_speak_rate"]
        < result["arms"]["b1_always_speak"]["high_risk_false_speak_rate"]
    )


def test_result_is_aggregate_only_and_contains_no_fixture_content():
    result = pe.evaluate_file(FIXTURE)
    rendered = json.dumps(result, ensure_ascii=False, sort_keys=True)

    for forbidden in ("有没有人懂", "私聊", "p1", "p2", "技术问题", "群友"):
        assert forbidden not in rendered
    assert "probability" not in rendered
    keys = set()

    def collect(value):
        if isinstance(value, dict):
            keys.update(value)
            for item in value.values():
                collect(item)
        elif isinstance(value, list):
            for item in value:
                collect(item)

    collect(result)
    assert "brier" not in keys
    assert "ece" not in keys


def test_schema_mutations_fail_with_fixed_content_free_codes():
    base = payload()
    mutations = []
    changed = copy.deepcopy(base)
    changed["schema_version"] = 99
    mutations.append(changed)
    changed = copy.deepcopy(base)
    changed["arms"] = changed["arms"][:-1]
    mutations.append(changed)
    changed = copy.deepcopy(base)
    changed["cases"][0]["current"]["text"] = "token=privatevalue"
    mutations.append(changed)
    changed = copy.deepcopy(base)
    changed["cases"][0]["current"]["speaker"] = "real-user"
    mutations.append(changed)
    changed = copy.deepcopy(base)
    changed["cases"][0]["gold"]["decision"] = "maybe"
    mutations.append(changed)

    for item in mutations:
        result = pe.evaluate_payload(item)
        assert result["case_count"] == 0
        assert result["failures"] and result["failures"][0].startswith("schema:")
        rendered = repr(result)
        assert "privatevalue" not in rendered
        assert "real-user" not in rendered


def test_fixture_has_required_strata_and_label_coverage():
    data = payload()
    strata = {item["stratum"] for item in data["cases"]}
    decisions = {name: sum(1 for item in data["cases"] if item["gold"]["decision"] == name) for name in pe._DECISIONS}

    assert pe.REQUIRED_STRATA <= strata
    assert all(count >= 5 for count in decisions.values())
    assert len({item["id"] for item in data["cases"]}) == len(data["cases"])
    assert len({item["category"] for item in data["cases"]}) == len(data["cases"])


def test_evaluator_has_no_runtime_network_model_or_storage_imports():
    source = inspect.getsource(pe)
    forbidden = (
        "import runtime",
        "from .runtime",
        "import socket",
        "import requests",
        "import httpx",
        "import sqlite3",
        "import asyncio",
        "import threading",
        "import subprocess",
        "os.getenv",
    )
    assert not any(item in source for item in forbidden)
