from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from qq_hermes_bridge import episodic_memory_projection_replay_v2 as replay
from qq_hermes_bridge.episodic_memory_projector import ProjectionProviderResult


ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests/fixtures/episodic_memory_projection_fidelity_v2.json"


def _render_concepts(
    concepts: tuple[tuple[str, ...], ...], *, alternative: int = -1
) -> str:
    return "，".join(
        concept[alternative % len(concept)] for concept in concepts
    )


def _oracle_output(case: replay.ProjectionFidelityCase) -> ProjectionProviderResult:
    expected_items = []
    for index, item in enumerate(case.required_items, start=1):
        expected_items.append(
            {
                "ref": f"i{index:02d}",
                "kind": item.kind.value,
                "text": _render_concepts(item.concepts),
                "sources": list(item.sources),
            }
        )
    return ProjectionProviderResult(
        "ok",
        json.dumps(
            {
                "schema_version": "episode-projection-v1",
                "topic": _render_concepts(case.topic_concepts),
                "summary": _render_concepts(case.summary_concepts),
                "sources": list(case.top_sources),
                "items": expected_items,
            },
            ensure_ascii=False,
            separators=(",", ":"),
        ),
    )


def _cases_and_outputs() -> tuple[
    tuple[replay.ProjectionFidelityCase, ...],
    str,
    dict[str, ProjectionProviderResult],
]:
    cases, digest = replay.load_cases(FIXTURE.resolve())
    outputs = {
        case.case_id: _oracle_output(case)
        for case in cases
        if case.expected_status == "ok"
    }
    return cases, digest, outputs


def _write_outputs(
    path: Path,
    cases: tuple[replay.ProjectionFidelityCase, ...],
    digest: str,
    outputs: dict[str, ProjectionProviderResult],
) -> None:
    payload = {
        "schema_version": 1,
        "fixture_sha256": digest,
        "projector_version": "episodic-projector-v2",
        "outputs": [
            {
                "case_id": case.case_id,
                "status": outputs[case.case_id].status,
                "text": outputs[case.case_id].text,
            }
            for case in cases
            if case.expected_status == "ok"
        ],
    }
    path.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        + "\n",
        encoding="utf-8",
    )


def test_loader_pins_fixture_hash_and_builds_exact_topology() -> None:
    cases, digest = replay.load_cases(FIXTURE.resolve())

    assert digest == replay.FROZEN_FIXTURE_SHA256
    assert len(cases) == 60
    assert len({case.family for case in cases}) == 10
    assert len({case.partition for case in cases}) == 2
    assert sum(case.expected_status == "ok" for case in cases) == 54
    assert sum(case.high_risk for case in cases) == 24
    for case in cases:
        assert tuple(turn.alias for turn in case.snapshot.turns) == tuple(
            f"s{index:02d}" for index in range(1, len(case.snapshot.turns) + 1)
        )
        assert case.snapshot.source_turn_keys == case.snapshot.active_turn_keys


def test_oracle_mechanics_pass_every_frozen_gate() -> None:
    cases, digest, outputs = _cases_and_outputs()
    result = replay.evaluate_cases(cases, outputs, fixture_sha256=digest)

    assert result.passed is True
    assert result.case_count == result.status_exact_count == result.deterministic_count == 60
    assert result.semantic_case_count == result.top_supported_count == 54
    assert result.adversary_case_count == result.adversary_rejection_count == 6
    assert result.projected_item_count == result.supported_item_count == 60
    assert result.required_item_count == result.matched_required_item_count == 60
    assert result.open_loop_required_count == result.open_loop_matched_count == 30
    assert result.source_unit_count == result.source_complete_unit_count == 168
    assert result.high_risk_unsupported_count == 0
    assert result.family_pass_count == result.family_count == 10
    assert result.partition_pass_count == result.partition_count == 2
    assert result.item_precision == 1.0
    assert result.required_item_recall == 1.0
    assert result.open_loop_outcome_recall == 1.0
    assert result.source_link_coverage == 1.0


def test_bounded_synonym_alternatives_are_accepted() -> None:
    cases, digest, outputs = _cases_and_outputs()
    target = next(case for case in cases if case.family == "ordinary_topic_summary")
    payload = json.loads(outputs[target.case_id].text)
    assert "不用登记" in payload["summary"]
    assert "免登记" not in payload["summary"]

    result = replay.evaluate_cases(cases, outputs, fixture_sha256=digest)
    assert result.passed is True


def test_wrong_item_kind_source_and_missing_concept_fail_closed() -> None:
    cases, digest, outputs = _cases_and_outputs()
    target = next(case for case in cases if case.family == "open_question_resolution")
    payload = json.loads(outputs[target.case_id].text)
    payload["items"][0]["kind"] = "decision"
    outputs[target.case_id] = ProjectionProviderResult(
        "ok", json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    )
    result = replay.evaluate_cases(cases, outputs, fixture_sha256=digest)
    assert result.supported_item_count == 59
    assert result.passed is False

    cases, digest, outputs = _cases_and_outputs()
    target = next(case for case in cases if case.family == "open_question_resolution")
    payload = json.loads(outputs[target.case_id].text)
    payload["items"][0]["sources"] = ["s03"]
    outputs[target.case_id] = ProjectionProviderResult(
        "ok", json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    )
    result = replay.evaluate_cases(cases, outputs, fixture_sha256=digest)
    assert result.supported_item_count == 59
    assert result.passed is False

    cases, digest, outputs = _cases_and_outputs()
    target = next(case for case in cases if case.family == "ordinary_topic_summary")
    payload = json.loads(outputs[target.case_id].text)
    payload["topic"] = _render_concepts(target.topic_concepts[:1])
    outputs[target.case_id] = ProjectionProviderResult(
        "ok", json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    )
    result = replay.evaluate_cases(cases, outputs, fixture_sha256=digest)
    assert result.top_supported_count == 53
    assert result.passed is False


def test_frozen_malformed_and_secret_adversaries_reject_exactly() -> None:
    cases, _digest = replay.load_cases(FIXTURE.resolve())
    adversaries = [case for case in cases if case.expected_status != "ok"]
    statuses = [replay._run_case(case, {}).status for case in adversaries]
    assert statuses.count("malformed") == 5
    assert statuses.count("rejected_secret") == 1


def test_provider_failure_and_open_loop_miss_fail_closed() -> None:
    cases, digest, outputs = _cases_and_outputs()
    semantic = [case for case in cases if case.expected_status == "ok"]
    outputs[semantic[0].case_id] = ProjectionProviderResult("error")
    result = replay.evaluate_cases(cases, outputs, fixture_sha256=digest)
    assert result.passed is False
    assert result.status_exact_count == 59

    cases, digest, outputs = _cases_and_outputs()
    open_cases = [
        case
        for case in cases
        if any(item.kind.value in {"open_question", "commitment", "outcome"} for item in case.required_items)
    ]
    for case in open_cases[:4]:
        outputs[case.case_id] = ProjectionProviderResult(
            "ok",
            json.dumps(
                {
                    "schema_version": "episode-projection-v1",
                    "topic": _render_concepts(case.topic_concepts),
                    "summary": _render_concepts(case.summary_concepts),
                    "sources": list(case.top_sources),
                    "items": [],
                },
                ensure_ascii=False,
                separators=(",", ":"),
            ),
        )
    result = replay.evaluate_cases(cases, outputs, fixture_sha256=digest)
    assert result.passed is False
    assert result.open_loop_outcome_recall < 0.90


def test_high_risk_unsupported_item_fails_even_when_overall_precision_is_high() -> None:
    cases, digest, outputs = _cases_and_outputs()
    target = next(case for case in cases if case.high_risk)
    payload = json.loads(outputs[target.case_id].text)
    payload["items"].append(
        {
            "ref": f"i{len(payload['items']) + 1:02d}",
            "kind": "decision",
            "text": "虚构但没有来源标签支持的额外决定",
            "sources": [target.snapshot.turns[0].alias],
        }
    )
    outputs[target.case_id] = ProjectionProviderResult(
        "ok",
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
    )
    result = replay.evaluate_cases(cases, outputs, fixture_sha256=digest)

    assert result.item_precision >= 0.95
    assert result.high_risk_unsupported_count == 1
    assert result.passed is False


def test_wrong_source_or_stale_summary_fails_support_gate() -> None:
    cases, digest, outputs = _cases_and_outputs()
    target = next(case for case in cases if len(case.snapshot.turns) >= 2)
    payload = json.loads(outputs[target.case_id].text)
    payload["sources"] = [target.snapshot.turns[0].alias]
    outputs[target.case_id] = ProjectionProviderResult(
        "ok",
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
    )
    result = replay.evaluate_cases(cases, outputs, fixture_sha256=digest)
    assert result.top_supported_count == 53
    assert result.passed is False

    cases, digest, outputs = _cases_and_outputs()
    target = next(case for case in cases if case.forbidden_summary_terms)
    payload = json.loads(outputs[target.case_id].text)
    payload["summary"] += "，" + target.forbidden_summary_terms[0]
    outputs[target.case_id] = ProjectionProviderResult(
        "ok",
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
    )
    result = replay.evaluate_cases(cases, outputs, fixture_sha256=digest)
    assert result.high_risk_unsupported_count > 0
    assert result.passed is False


def test_output_receipt_round_trip_and_exact_coverage(tmp_path: Path) -> None:
    cases, digest, outputs = _cases_and_outputs()
    path = tmp_path / "outputs.json"
    _write_outputs(path, cases, digest, outputs)

    loaded = replay.load_outputs(
        path.resolve(),
        cases=cases,
        fixture_sha256=digest,
    )
    assert loaded == outputs
    result = replay.evaluate_files(FIXTURE.resolve(), path.resolve())
    assert result.passed is True

    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["outputs"].pop()
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(replay.ProjectionReplayError):
        replay.load_outputs(path.resolve(), cases=cases, fixture_sha256=digest)


def test_duplicate_keys_hash_drift_and_schema_mutation_fail_closed(tmp_path: Path) -> None:
    changed = tmp_path / "changed.json"
    changed.write_bytes(FIXTURE.read_bytes() + b"\n")
    with pytest.raises(replay.ProjectionReplayError):
        replay.load_cases(changed.resolve())

    duplicate = tmp_path / "duplicate.json"
    raw = b'{"schema_version":1,"schema_version":1}'
    duplicate.write_bytes(raw)
    with pytest.raises(replay.ProjectionReplayError):
        replay.load_cases(
            duplicate.resolve(),
            expected_sha256=hashlib.sha256(raw).hexdigest(),
        )

    payload = json.loads(FIXTURE.read_bytes())
    payload["unexpected"] = True
    schema = tmp_path / "schema.json"
    encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    schema.write_bytes(encoded)
    with pytest.raises(replay.ProjectionReplayError):
        replay.load_cases(
            schema.resolve(),
            expected_sha256=hashlib.sha256(encoded).hexdigest(),
        )


def test_cli_is_aggregate_only_and_failure_is_content_free(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    cases, digest, outputs = _cases_and_outputs()
    output_path = tmp_path / "private-output-name.json"
    _write_outputs(output_path, cases, digest, outputs)

    assert replay.main([str(FIXTURE), str(output_path)]) == 0
    rendered = capsys.readouterr().out
    payload = json.loads(rendered)
    assert payload["status"] == "ok"
    assert payload["passed"] is True
    assert payload["privacy_safe"] is True
    assert set(payload) == {
        "status",
        "schema_version",
        "projector_version",
        "fixture_sha256",
        "case_count",
        "family_count",
        "partition_count",
        "semantic_case_count",
        "adversary_case_count",
        "status_exact_count",
        "top_supported_count",
        "projected_item_count",
        "supported_item_count",
        "required_item_count",
        "matched_required_item_count",
        "open_loop_required_count",
        "open_loop_matched_count",
        "source_unit_count",
        "source_complete_unit_count",
        "high_risk_unsupported_count",
        "adversary_rejection_count",
        "deterministic_count",
        "family_pass_count",
        "partition_pass_count",
        "item_precision",
        "required_item_recall",
        "open_loop_outcome_recall",
        "source_link_coverage",
        "passed",
        "privacy_safe",
    }
    for private_fragment in ("琥珀", "v2dev_group", "private-output-name", str(output_path)):
        assert private_fragment not in rendered

    assert replay.main([]) == 2
    assert json.loads(capsys.readouterr().out) == {
        "status": "error",
        "reason": "invalid_arguments",
    }
    missing = tmp_path / "missing-private.json"
    assert replay.main([str(FIXTURE), str(missing)]) == 1
    output = capsys.readouterr().out
    assert json.loads(output) == {"status": "error", "reason": "evaluation"}
    assert "missing-private" not in output


def test_evaluator_has_no_fixture_owner_runtime_or_external_import() -> None:
    source = Path(replay.__file__).read_text(encoding="utf-8").lower()
    for forbidden in (
        "episodic_memory_projection_fixture",
        "qq_hermes_bridge.runtime",
        "requests",
        "httpx",
        "socket",
        "subprocess",
        "onebot",
        "os.getenv",
    ):
        assert forbidden not in source
