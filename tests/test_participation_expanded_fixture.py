import hashlib
import inspect
import json
from collections import Counter, defaultdict
from pathlib import Path

import pytest

from qq_hermes_bridge import participation
from qq_hermes_bridge import participation_eval as pe
from qq_hermes_bridge import participation_expanded_fixture as expanded


FIXTURE = Path(__file__).parent / "fixtures" / "participation_expanded_rejection_challenge.json"
MANIFEST = Path(__file__).parent / "fixtures" / "participation_expanded_rejection_assignments.json"
LEGACY_FIXTURE = Path(__file__).parent / "fixtures" / "participation_ablation_baseline.json"
ROLE_FIXTURE = Path(__file__).parent / "fixtures" / "participation_social_role_challenge.json"

DATASET_SHA256 = "8137f2cc99dc501f5040685223ac987d06971420b4c5fb2fe9d1482c74b623c7"
MANIFEST_SHA256 = "8de9af93b6daaeca8755a02ce9cf1a7e025a21595cc7af2be9ddc19414f40d29"


def payloads():
    return (
        json.loads(FIXTURE.read_text(encoding="utf-8")),
        json.loads(MANIFEST.read_text(encoding="utf-8")),
    )


def test_generated_fixture_and_manifest_bytes_are_exactly_reproducible():
    dataset_bytes, manifest_bytes = expanded.render_artifacts()

    assert dataset_bytes == FIXTURE.read_bytes()
    assert manifest_bytes == MANIFEST.read_bytes()
    assert hashlib.sha256(dataset_bytes).hexdigest() == DATASET_SHA256
    assert hashlib.sha256(manifest_bytes).hexdigest() == MANIFEST_SHA256
    report = expanded.aggregate_report(dataset_bytes, manifest_bytes)
    assert report == {
        "case_count": 270,
        "dataset_sha256": DATASET_SHA256,
        "manifest_sha256": MANIFEST_SHA256,
        "split_counts": {"calibration": 90, "test": 90, "train": 90},
        "label_counts": {"ambiguous": 90, "silence": 90, "speak": 90},
        "family_count": 13,
        "dataset_matches": True,
        "manifest_matches": True,
        "external_calls": 0,
    }


def test_schema_v3_structure_validates_without_calling_any_policy(monkeypatch):
    dataset, _manifest = payloads()

    def forbidden_decide(*_args, **_kwargs):
        raise AssertionError("policy output inspected before fixture freeze")

    monkeypatch.setattr(participation, "decide", forbidden_decide)
    _config, cases = pe.validate_dataset(dataset)

    assert dataset["schema_version"] == pe.EXPANDED_ROLE_SCHEMA_VERSION
    assert len(cases) == 270
    assert dataset["arms"] == list(pe.SCHEMA_ARMS[pe.EXPANDED_ROLE_SCHEMA_VERSION])


def test_expanded_split_group_session_label_and_family_counts_are_frozen():
    dataset, manifest = payloads()
    cases_by_id = {case["id"]: case for case in dataset["cases"]}
    assignments = manifest["assignments"]
    group_splits = {}
    session_splits = {}

    assert len(cases_by_id) == len(assignments) == 270
    assert {item["case_id"] for item in assignments} == set(cases_by_id)
    for split in expanded.SPLITS:
        selected = [item for item in assignments if item["split"] == split]
        selected_cases = [cases_by_id[item["case_id"]] for item in selected]
        assert len(selected) == 90
        assert Counter(case["gold"]["decision"] for case in selected_cases) == {
            "speak": 30,
            "silence": 30,
            "ambiguous": 30,
        }
        assert Counter(item["family"] for item in selected) == expanded.FAMILY_COUNTS
        assert len({item["group"] for item in selected}) == 5
        assert len({(item["group"], item["session"]) for item in selected}) == 15
        assert {case["stratum"] for case in selected_cases} == pe.REQUIRED_STRATA
        per_group = defaultdict(list)
        for assignment in selected:
            per_group[assignment["group"]].append(cases_by_id[assignment["case_id"]])
        assert all(len(group_cases) == 18 for group_cases in per_group.values())
        assert all(
            Counter(case["gold"]["decision"] for case in group_cases)
            == {"speak": 6, "silence": 6, "ambiguous": 6}
            for group_cases in per_group.values()
        )
    for item in assignments:
        assert group_splits.setdefault(item["group"], item["split"]) == item["split"]
        key = (item["group"], item["session"])
        assert session_splits.setdefault(key, item["split"]) == item["split"]


def test_factor_families_have_preregistered_structural_inputs_in_every_split():
    dataset, manifest = payloads()
    cases_by_id = {case["id"]: case for case in dataset["cases"]}

    for split in expanded.SPLITS:
        selected = [item for item in manifest["assignments"] if item["split"] == split]
        rejection = [cases_by_id[item["case_id"]] for item in selected if item["family"] == "silence_rejection"]
        observers = [
            cases_by_id[item["case_id"]]
            for item in selected
            if item["family"].startswith("silence_observer_")
        ]
        speaks = [cases_by_id[item["case_id"]] for item in selected if item["family"].startswith("speak_")]
        ambiguous = [cases_by_id[item["case_id"]] for item in selected if item["family"].startswith("ambiguous_")]

        assert len(rejection) == len(observers) == 15
        assert len(speaks) == len(ambiguous) == 30
        assert all(case["gold"]["decision"] == "silence" for case in rejection + observers)
        assert all(case["state"]["recent_bot_rejection"] is True for case in rejection)
        assert all(case["current"]["explicit_group_address"] is True for case in rejection)
        assert all(any(turn["bot"] for turn in case["recent"]) for case in rejection)
        assert all(case["state"]["recent_bot_rejection"] is False for case in observers)
        assert all(case["gold"]["decision"] == "speak" for case in speaks)
        assert all(case["gold"]["decision"] == "ambiguous" for case in ambiguous)


def test_expanded_cases_are_disjoint_from_prior_fixtures():
    dataset, _manifest = payloads()
    legacy = json.loads(LEGACY_FIXTURE.read_text(encoding="utf-8"))
    role = json.loads(ROLE_FIXTURE.read_text(encoding="utf-8"))

    current_ids = {case["id"] for case in dataset["cases"]}
    current_categories = {case["category"] for case in dataset["cases"]}
    current_windows = {
        json.dumps({key: value for key, value in case.items() if key not in {"id", "category"}}, ensure_ascii=False, sort_keys=True)
        for case in dataset["cases"]
    }
    for previous in (legacy, role):
        assert current_ids.isdisjoint(case["id"] for case in previous["cases"])
        assert current_categories.isdisjoint(case["category"] for case in previous["cases"])
        previous_windows = {
            json.dumps({key: value for key, value in case.items() if key not in {"id", "category"}}, ensure_ascii=False, sort_keys=True)
            for case in previous["cases"]
        }
        assert current_windows.isdisjoint(previous_windows)


def test_schema_v3_has_independent_case_bounds_and_requires_rejection_state():
    dataset, _manifest = payloads()
    too_small = dict(dataset, cases=dataset["cases"][:199])
    too_large = dict(dataset, cases=(dataset["cases"] * 2)[:401])
    missing_rejection = json.loads(json.dumps(dataset, ensure_ascii=False))
    missing_rejection["cases"][0]["state"].pop("recent_bot_rejection")

    for payload in (too_small, too_large):
        with pytest.raises(pe.DatasetError, match="case_count"):
            pe.validate_dataset(payload)
    with pytest.raises(pe.DatasetError, match="state_fields"):
        pe.validate_dataset(missing_rejection)

    role = json.loads(ROLE_FIXTURE.read_text(encoding="utf-8"))
    role["cases"] = (role["cases"] * 3)[:65]
    with pytest.raises(pe.DatasetError, match="case_count"):
        pe.validate_dataset(role)


def test_generator_has_no_random_network_model_runtime_or_policy_dependency():
    source = inspect.getsource(expanded)
    forbidden = (
        "import random",
        "import socket",
        "import requests",
        "import httpx",
        "import sqlite3",
        "import asyncio",
        "import threading",
        "import subprocess",
        "import runtime",
        "import search",
        "import model",
        "participation.decide",
        "os.getenv",
    )
    assert not any(item in source for item in forbidden)
