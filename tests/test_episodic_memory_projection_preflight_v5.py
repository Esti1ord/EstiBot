from __future__ import annotations

import json
from pathlib import Path

from qq_hermes_bridge import episodic_memory_projection_preflight_v5 as preflight


ROOT = Path(__file__).resolve().parents[1]


def _paths() -> tuple[Path, ...]:
    return tuple((ROOT / value).resolve() for value in preflight.PREVIOUS_FIXTURE_PATHS)


def test_v5_preflight_passes_before_renderer_open() -> None:
    result = preflight.run_preflight(_paths())
    assert result.passed is True
    assert result.case_count == 60
    assert result.identifier_overlap_count == 0
    assert result.source_fingerprint_overlap_count == 0
    assert result.old_fixture_new_token_overlap_count == 0
    assert result.label_satisfiable_case_count == 60
    assert result.skeleton_exact_count == 60
    assert result.status_exact_count == 60
    assert result.family_complete_count == 10
    assert result.partition_complete_count == 2
    assert result.renderer_call_count == 0


def test_v5_preflight_cli_is_aggregate_only(capsys) -> None:
    assert preflight.main([]) == 0
    rendered = capsys.readouterr().out
    result = json.loads(rendered)
    assert result["passed"] is True
    for forbidden in (
        "case_id",
        "group_key",
        "session_key",
        "episode_key",
        "霁川",
        "tests/fixtures",
    ):
        assert forbidden not in rendered


def test_preflight_owner_cannot_import_or_call_renderer() -> None:
    source = (
        ROOT / "qq_hermes_bridge/episodic_memory_projection_preflight_v5.py"
    ).read_text(encoding="utf-8")
    for forbidden in (
        "episodic_memory_outcome_projector",
        "episodic_memory_extractive_projector",
        "render_outcome_anchored_projection",
        "render_extractive_projection",
        "runtime",
        "httpx",
        "requests",
        "subprocess",
        "onebot",
    ):
        assert f"import {forbidden}" not in source
        assert f"from .{forbidden}" not in source
