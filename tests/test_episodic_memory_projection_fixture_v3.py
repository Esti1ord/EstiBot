from __future__ import annotations

import hashlib
import json
import unicodedata
from pathlib import Path

import pytest

from qq_hermes_bridge import episodic_memory_projection_fixture_v3 as fixture


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = ROOT / fixture.FIXTURE_PATH


def _load(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def _fingerprint(text: str) -> str:
    normalized = " ".join(unicodedata.normalize("NFKC", text).casefold().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def test_generated_v3_fixture_matches_tracked_frozen_bytes() -> None:
    raw = fixture.fixture_bytes()
    assert raw == FIXTURE_PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == fixture.FROZEN_FIXTURE_SHA256
    assert fixture.fixture_sha256() == fixture.FROZEN_FIXTURE_SHA256


def test_v3_fixture_has_exact_topology_and_structural_labels() -> None:
    document = fixture.build_fixture_document()
    fixture.validate_fixture_document(document)
    cases = document["cases"]
    assert len(cases) == 60
    assert {case["family"] for case in cases} == set(fixture.FAMILY_ORDER)
    assert sum(case["partition"] == "development" for case in cases) == 30
    assert sum(case["partition"] == "confirmation" for case in cases) == 30
    assert sum(bool(case["high_risk"]) for case in cases) >= 24
    assert sum(case["family"] == "parser_adversary" for case in cases) == 6
    for case in cases:
        expected = case["expected"]
        assert expected["top_sources"]
        assert [slot["ref"] for slot in expected["slots"]] == [
            f"i{index:02d}" for index in range(1, len(expected["slots"]) + 1)
        ]


def test_v3_identifiers_and_source_fingerprints_are_disjoint_from_v1_v2() -> None:
    current = _load(FIXTURE_PATH)
    earlier = [
        _load(ROOT / "tests/fixtures/episodic_memory_projection_fidelity_v1.json"),
        _load(ROOT / "tests/fixtures/episodic_memory_projection_fidelity_v2.json"),
    ]
    current_ids = {
        case[field]
        for case in current["cases"]
        for field in ("case_id", "group_key", "session_key", "episode_key")
    }
    old_ids = {
        case[field]
        for document in earlier
        for case in document["cases"]
        for field in ("case_id", "group_key", "session_key", "episode_key")
    }
    assert current_ids.isdisjoint(old_ids)

    current_sources = {
        _fingerprint(turn["text"])
        for case in current["cases"]
        for turn in case["turns"]
    }
    old_sources = {
        _fingerprint(turn["text"])
        for document in earlier
        for case in document["cases"]
        for turn in case["turns"]
    }
    assert current_sources.isdisjoint(old_sources)
    old_raw = "\n".join(
        turn["text"]
        for document in earlier
        for case in document["cases"]
        for turn in case["turns"]
    )
    assert all(token not in old_raw for token in fixture.TOKENS)


def test_fixture_validation_rejects_schema_topology_and_old_token_mutations() -> None:
    document = fixture.build_fixture_document()
    hostile = json.loads(json.dumps(document, ensure_ascii=False))
    hostile["cases"][0]["unexpected"] = True
    with pytest.raises(fixture.HostProjectionFixtureError):
        fixture.validate_fixture_document(hostile)

    hostile = json.loads(json.dumps(document, ensure_ascii=False))
    hostile["cases"][0]["expected"]["slots"][0:0] = [
        {"ref": "i77", "kind": "decision", "sources": ["s01"]}
    ]
    with pytest.raises(fixture.HostProjectionFixtureError):
        fixture.validate_fixture_document(hostile)

    hostile = json.loads(json.dumps(document, ensure_ascii=False))
    hostile["cases"][0]["turns"][0]["text"] = "琥珀旧挑战内容"
    with pytest.raises(fixture.HostProjectionFixtureError):
        fixture.validate_fixture_document(hostile)


def test_fixture_owner_has_no_projector_evaluator_or_external_imports() -> None:
    source = (ROOT / "qq_hermes_bridge/episodic_memory_projection_fixture_v3.py").read_text(
        encoding="utf-8"
    )
    for forbidden in (
        "episodic_memory_host_projector",
        "episodic_memory_projection_replay",
        "runtime",
        "httpx",
        "requests",
        "subprocess",
        "onebot",
    ):
        assert f"import {forbidden}" not in source
        assert f"from .{forbidden}" not in source


def test_fixture_cli_writes_exact_bytes(tmp_path: Path, capsys) -> None:
    target = tmp_path / "fixture.json"
    assert fixture.main(["--write", str(target)]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output == {
        "case_count": 60,
        "fixture_sha256": fixture.FROZEN_FIXTURE_SHA256,
    }
    assert target.read_bytes() == fixture.fixture_bytes()
