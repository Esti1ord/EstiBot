from __future__ import annotations

import copy
import hashlib
from pathlib import Path

import pytest

from qq_hermes_bridge import episodic_memory_projection_fixture_v5 as fixture


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = ROOT / fixture.FIXTURE_PATH


def test_v5_fixture_has_exact_topology_and_satisfiable_labels() -> None:
    document = fixture.build_fixture_document()
    fixture.validate_fixture_document(document)
    assert len(document["cases"]) == 60
    assert sum(case["partition"] == "development" for case in document["cases"]) == 30
    assert sum(case["partition"] == "confirmation" for case in document["cases"]) == 30
    assert sum(bool(case["high_risk"]) for case in document["cases"]) >= 24


@pytest.mark.parametrize(
    ("field", "code"),
    (
        ("topic_concepts", "topic_satisfiability"),
        ("summary_concepts", "summary_satisfiability"),
    ),
)
def test_v5_fixture_rejects_unsatisfiable_surface_labels(field: str, code: str) -> None:
    hostile = copy.deepcopy(fixture.build_fixture_document())
    hostile["cases"][0]["expected"][field] = [["来源中不存在的连续短语"]]
    with pytest.raises(fixture.ExtractiveProjectionFixtureError, match=code):
        fixture.validate_fixture_document(hostile)


def test_v5_fixture_rejects_unsatisfiable_item_and_stale_term_labels() -> None:
    hostile = copy.deepcopy(fixture.build_fixture_document())
    case = next(case for case in hostile["cases"] if case["expected"]["required_items"])
    case["expected"]["required_items"][0]["concepts"] = [["不存在的合成事项"]]
    with pytest.raises(fixture.ExtractiveProjectionFixtureError, match="item_satisfiability"):
        fixture.validate_fixture_document(hostile)

    hostile = copy.deepcopy(fixture.build_fixture_document())
    case = next(case for case in hostile["cases"] if case["expected"]["forbidden_summary_terms"])
    case["expected"]["forbidden_summary_terms"] = ["从未出现的旧状态"]
    with pytest.raises(
        fixture.ExtractiveProjectionFixtureError,
        match="forbidden_term_satisfiability",
    ):
        fixture.validate_fixture_document(hostile)


def test_v5_fixture_matches_tracked_bytes_after_freeze() -> None:
    if not fixture.FROZEN_FIXTURE_SHA256:
        pytest.skip("fixture preflight has not yet been frozen")
    raw = fixture.fixture_bytes()
    assert raw == FIXTURE_PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == fixture.FROZEN_FIXTURE_SHA256


def test_fixture_owner_has_no_projector_evaluator_or_external_imports() -> None:
    source = (
        ROOT / "qq_hermes_bridge/episodic_memory_projection_fixture_v5.py"
    ).read_text(encoding="utf-8")
    for forbidden in (
        "episodic_memory_outcome_projector",
        "episodic_memory_projection_replay",
        "runtime",
        "httpx",
        "requests",
        "subprocess",
        "onebot",
    ):
        assert f"import {forbidden}" not in source
        assert f"from .{forbidden}" not in source
