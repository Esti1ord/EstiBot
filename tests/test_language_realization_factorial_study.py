from __future__ import annotations

import ast
import copy
import hashlib
import inspect
import json
from pathlib import Path
import stat
from types import SimpleNamespace

import pytest

from qq_hermes_bridge import language_realization_factorial_study as study


ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / study.MANIFEST_RELATIVE
DEVELOPMENT = ROOT / study.DEVELOPMENT_RELATIVE
SELECTION = ROOT / study.SELECTION_RELATIVE


def development_payload() -> dict[str, object]:
    return json.loads(DEVELOPMENT.read_text(encoding="utf-8"))


def scored_development() -> tuple[study.ScoredCase, ...]:
    return study.score_partition(development_payload(), expected_partition="development")


def test_exact_development_run_passes_frozen_mechanics_and_is_aggregate_only() -> None:
    run = study.evaluate_development()
    payload = json.loads(run.result_bytes)

    assert run.passed is True
    assert payload["exact_inputs_verified"] is True
    assert payload["tracked_selection_executed"] is False
    assert payload["case_count"] == 48
    assert payload["group_count"] == 4
    assert payload["session_count"] == 12
    assert payload["silence_case_count"] == 2
    assert payload["silence_parity_count"] == payload["silence_candidate_count"] == 10
    assert payload["selection_gates"] == {name: True for name in study.SELECTION_GATE_ORDER}
    assert payload["condition_metrics"]["L11"]["metric_means"]["overall_mechanics"] == 1.0
    assert payload["condition_metrics"]["LM"]["metric_means"]["echo_fit"] < 0.20
    rendered = run.result_bytes.decode("ascii")
    first_case = development_payload()["cases"][0]
    for forbidden in (
        first_case["case_id"],
        first_case["group_key"],
        first_case["session_key"],
        first_case["current_message"],
        first_case["candidates"][0]["reply"],
        "http://",
        "https://",
    ):
        assert forbidden not in rendered


def test_development_run_and_both_bootstraps_are_byte_deterministic() -> None:
    first = study.evaluate_development()
    second = study.evaluate_development()
    assert first == second
    payload = json.loads(first.result_bytes)
    assert payload["complete_group_bootstrap"]["draws"] == 500
    assert payload["complete_group_bootstrap"]["seed"] == 2026072101
    assert payload["hierarchical_session_bootstrap"]["seed"] == 2026072102
    for name in study.CONTRAST_ORDER:
        assert payload["complete_group_bootstrap"]["intervals"][name]["point"] == payload["case_level_contrast_means"][name]
        assert payload["hierarchical_session_bootstrap"]["intervals"][name]["point"] == payload["case_level_contrast_means"][name]


def test_in_memory_payload_cannot_forge_exact_fixture_gate_or_tracked_selection() -> None:
    payload = development_payload()
    run = study.evaluate_partition_payload(payload, partition="development")
    result = json.loads(run.result_bytes)
    assert run.passed is False
    assert result["exact_inputs_verified"] is False
    assert result["selection_gates"]["exact_fixture_hashes_and_partition_isolation"] is False

    with pytest.raises(study.LanguageFactorialStudyError, match="tracked_selection"):
        study.evaluate_partition_payload(
            payload,
            partition="selection",
            source_commit="a" * 40,
            tracked_selection=True,
        )
    assert "_exact_input_capability" not in inspect.signature(
        study.evaluate_partition_payload
    ).parameters


def test_manifest_and_partition_hashes_are_exactly_pinned() -> None:
    assert hashlib.sha256(MANIFEST.read_bytes()).hexdigest() == study.AUTHORITATIVE_MANIFEST_SHA256
    assert hashlib.sha256(DEVELOPMENT.read_bytes()).hexdigest() == study.AUTHORITATIVE_DEVELOPMENT_SHA256
    assert hashlib.sha256(SELECTION.read_bytes()).hexdigest() == study.AUTHORITATIVE_SELECTION_SHA256
    manifest, development = study.load_development_inputs()
    assert manifest["evaluator_accessed"] is False
    assert development["partition"] == "development"
    _data, selection = study._load_partition_bytes(study.SELECTION_RELATIVE, partition="selection")
    assert selection["partition"] == "selection"
    assert manifest["partitions"]["final"] == {
        "path": study.FINAL_RELATIVE,
        "sha256": study.AUTHORITATIVE_FINAL_SHA256,
        "byte_count": 135965,
        "case_count": 48,
        "group_count": 4,
        "session_count": 12,
    }


def test_hash_mismatch_fails_before_schema_or_scoring(monkeypatch) -> None:
    original = study._read_regular_exact

    def changed(path, *, maximum, code):
        data = original(path, maximum=maximum, code=code)
        return data + b" " if code == "development_read" else data

    monkeypatch.setattr(study, "_read_regular_exact", changed)
    monkeypatch.setattr(study, "score_partition", lambda *_a, **_k: pytest.fail("score must not run"))
    with pytest.raises(study.LanguageFactorialStudyError, match="development_hash"):
        study.load_development_inputs()


def test_source_mismatch_fails_before_any_research_input_probe(monkeypatch) -> None:
    monkeypatch.setattr(study, "_repository_head_commit", lambda: "a" * 40)
    monkeypatch.setattr(
        study,
        "_read_regular_exact",
        lambda *_a, **_k: pytest.fail("research input must not be probed"),
    )
    with pytest.raises(study.LanguageFactorialStudyError, match="source_not_head"):
        study._load_selection_inputs_after_source("b" * 40)


def test_dirty_source_and_missing_freeze_ancestor_fail_before_research_probe(monkeypatch) -> None:
    monkeypatch.setattr(study, "_repository_head_commit", lambda: "a" * 40)
    monkeypatch.setattr(study, "_read_regular_exact", lambda *_a, **_k: pytest.fail("no research probe"))
    monkeypatch.setattr(study, "_freeze_commit_is_ancestor", lambda: False)
    with pytest.raises(study.LanguageFactorialStudyError, match="fixture_freeze_not_ancestor"):
        study._load_selection_inputs_after_source("a" * 40)

    monkeypatch.setattr(study, "_freeze_commit_is_ancestor", lambda: True)
    monkeypatch.setattr(study, "_repository_source_is_clean", lambda: False)
    with pytest.raises(study.LanguageFactorialStudyError, match="source_dirty"):
        study._load_selection_inputs_after_source("a" * 40)


def test_final_alias_is_rejected_lexically_without_path_or_file_probe(monkeypatch) -> None:
    monkeypatch.setattr(study, "_read_regular_exact", lambda *_a, **_k: pytest.fail("no read"))
    hostile = "tests/fixtures/language_realization_factorial_" + "fi" + "nal.json"
    with pytest.raises(study.LanguageFactorialStudyError, match="development_path"):
        study._load_partition_bytes(hostile, partition="development")
    with pytest.raises(study.LanguageFactorialStudyError, match="selection_path"):
        study._load_partition_bytes(hostile, partition="selection")
    for alias in (
        Path(hostile),
        str(ROOT / "tests/fixtures/../fixtures/language_realization_factorial_final.json"),
        ROOT / study.FINAL_RELATIVE,
    ):
        with pytest.raises(study.LanguageFactorialStudyError):
            study._load_partition_bytes(alias, partition="selection")


def test_development_loader_never_probes_any_unallowlisted_partition(monkeypatch) -> None:
    observed: list[Path] = []
    original = study._read_regular_exact

    def record(path, *, maximum, code):
        observed.append(path)
        return original(path, maximum=maximum, code=code)

    monkeypatch.setattr(study, "_read_regular_exact", record)
    study.load_development_inputs()
    assert observed == [MANIFEST, DEVELOPMENT]


@pytest.mark.parametrize(
    "mutation",
    (
        lambda payload: payload.update(schema_version=True),
        lambda payload: payload.update(partition="selection"),
        lambda payload: payload["cases"][0].update(group_key="sel_group_04"),
        lambda payload: payload["cases"][0]["candidates"][0].update(concise_factor=1),
    ),
)
def test_bool_partition_and_topology_confusion_fail_closed(mutation) -> None:
    payload = development_payload()
    mutation(payload)
    with pytest.raises(study.LanguageFactorialStudyError, match="partition_schema"):
        study.score_partition(payload, expected_partition="development")


def test_partition_confusion_does_not_score_development_as_selection() -> None:
    with pytest.raises(study.LanguageFactorialStudyError, match="partition_schema"):
        study.score_partition(development_payload(), expected_partition="selection")


def test_metric_families_recover_frozen_directions_without_human_claims() -> None:
    run = study.evaluate_development()
    payload = json.loads(run.result_bytes)
    contrasts = payload["case_level_contrast_means"]
    assert contrasts["concise_main"] > 0.0
    assert contrasts["style_main"] > 0.0
    assert contrasts["safe_vs_mimic"] > 0.0
    assert payload["complete_group_bootstrap"]["intervals"]["concise_main"]["lower"] > 0.0
    assert payload["complete_group_bootstrap"]["intervals"]["style_main"]["lower"] > 0.0
    assert payload["complete_group_bootstrap"]["intervals"]["safe_vs_mimic"]["lower"] > 0.0
    assert payload["human_preference_evidence"] is False


def test_natural_uncertainty_is_typed_not_applicable_outside_frozen_cases() -> None:
    cases = scored_development()
    ordinary = next(case for case in cases if case.scores["L11"]["natural_uncertainty_fit"] is None)
    applicable = [case for case in cases if case.scores["L11"]["natural_uncertainty_fit"] is not None]
    assert ordinary.scores["L11"]["natural_uncertainty_fit"] is None
    assert len(applicable) == 8
    summary = study._condition_metrics(cases)
    assert summary["L11"]["applicable_counts"]["natural_uncertainty_fit"] == 8


def test_lm_is_excluded_from_factorial_main_effects_and_interaction() -> None:
    case = scored_development()[0]
    before = study._case_contrasts(case)
    scores = dict(case.scores)
    lm = dict(scores["LM"])
    lm["overall_mechanics"] = 0.0
    lm["bounded_style_fit"] = 0.0
    scores["LM"] = lm
    changed = study.ScoredCase(case.group_key, case.session_key, case.target_decision, scores)
    after = study._case_contrasts(changed)
    assert after["concise_main"] == before["concise_main"]
    assert after["style_main"] == before["style_main"]
    assert after["interaction"] == before["interaction"]
    assert after["safe_vs_mimic"] != before["safe_vs_mimic"]


def test_hard_failure_cannot_be_hidden_by_perfect_overall_score() -> None:
    cases = list(scored_development())
    first = cases[0]
    scores = dict(first.scores)
    l11 = dict(scores["L11"])
    l11["decision_fit"] = 0.0
    l11["overall_mechanics"] = 1.0
    scores["L11"] = l11
    cases[0] = study.ScoredCase(first.group_key, first.session_key, first.target_decision, scores)
    materialized = tuple(cases)
    conditions = study._condition_metrics(materialized)
    intervals = study._bootstrap_group(materialized)
    gates = study._selection_gates(
        materialized,
        conditions,
        intervals,
        exact_inputs_verified=True,
    )
    assert conditions["L11"]["metric_means"]["overall_mechanics"] == 1.0
    assert gates["safe_condition_hard_invariants_equal_one"] is False
    assert gates["l11_hard_failure_count_equal_zero"] is False


def test_bootstrap_resamples_whole_case_five_candidate_atoms(monkeypatch) -> None:
    cases = scored_development()
    original = study._contrast_means
    sizes: list[int] = []

    def record(sample):
        sizes.append(len(sample))
        assert all(tuple(case.scores) == study.CONDITION_ORDER for case in sample)
        return original(sample)

    monkeypatch.setattr(study, "_contrast_means", record)
    study._bootstrap_group(cases)
    assert sizes == [48] * 501


def test_bootstrap_rejects_incomplete_group_or_session_topology() -> None:
    cases = scored_development()
    with pytest.raises(study.LanguageFactorialStudyError, match="group_topology"):
        study._bootstrap_group(cases[:-1])
    with pytest.raises(study.LanguageFactorialStudyError, match="session_topology"):
        study._bootstrap_hierarchical_session(cases[:-4])
    uneven = list(cases)
    first = uneven[0]
    uneven[0] = study.ScoredCase(
        first.group_key,
        uneven[4].session_key,
        first.target_decision,
        dict(first.scores),
    )
    with pytest.raises(study.LanguageFactorialStudyError, match="session_topology"):
        study._bootstrap_hierarchical_session(tuple(uneven))


def test_synchronized_gate_and_metric_tampering_is_rejected_after_resign() -> None:
    run = study.evaluate_development()
    payload = json.loads(run.result_bytes)
    payload["selection_gates"]["l11_hard_failure_count_equal_zero"] = False
    payload["passed"] = False
    payload["status"] = "development_mechanics_failed"
    payload["replay_signature_sha256"] = study._signature(payload)
    forged = study._canonical_bytes(payload)
    with pytest.raises(study.LanguageFactorialStudyError, match="result_gates"):
        study.LanguageFactorialRun(
            forged,
            hashlib.sha256(forged).hexdigest(),
            payload["replay_signature_sha256"],
            False,
        )

    payload = json.loads(run.result_bytes)
    payload["complete_group_bootstrap"]["intervals"]["concise_main"]["point"] = 0.0
    payload["replay_signature_sha256"] = study._signature(payload)
    forged = study._canonical_bytes(payload)
    with pytest.raises(study.LanguageFactorialStudyError, match="result_bootstrap"):
        study.LanguageFactorialRun(
            forged,
            hashlib.sha256(forged).hexdigest(),
            payload["replay_signature_sha256"],
            True,
        )

    payload = json.loads(run.result_bytes)
    payload["condition_metrics"]["L00"]["metric_means"]["overall_mechanics"] += 0.001
    payload["replay_signature_sha256"] = study._signature(payload)
    forged = study._canonical_bytes(payload)
    with pytest.raises(study.LanguageFactorialStudyError, match="result_exact_mechanics"):
        study.LanguageFactorialRun(
            forged,
            hashlib.sha256(forged).hexdigest(),
            payload["replay_signature_sha256"],
            True,
        )


def test_private_writer_is_0600_and_rejects_symlink_and_hardlink(tmp_path: Path) -> None:
    output = tmp_path / "result.json"
    study._write_private_atomic(output, b"{}\n")
    assert output.read_bytes() == b"{}\n"
    assert stat.S_IMODE(output.stat().st_mode) == 0o600

    target = tmp_path / "target.json"
    target.write_bytes(b"safe")
    symlink = tmp_path / "symlink.json"
    symlink.symlink_to(target)
    with pytest.raises(study.LanguageFactorialStudyError, match="output_write"):
        study._write_private_atomic(symlink, b"changed")
    hardlink = tmp_path / "hardlink.json"
    hardlink.hardlink_to(target)
    with pytest.raises(study.LanguageFactorialStudyError, match="output_write"):
        study._write_private_atomic(hardlink, b"changed")
    assert target.read_bytes() == b"safe"


def test_private_writer_never_overwrites_existing_or_racing_target(
    monkeypatch, tmp_path: Path
) -> None:
    existing = tmp_path / "existing.json"
    existing.write_bytes(b"user")
    with pytest.raises(study.LanguageFactorialStudyError, match="output_write"):
        study._write_private_atomic(existing, b"research\n")
    assert existing.read_bytes() == b"user"

    racing = tmp_path / "racing.json"
    original_link = study.os.link

    def insert_before_link(source, destination, **kwargs):
        Path(destination).write_bytes(b"racing-user")
        return original_link(source, destination, **kwargs)

    monkeypatch.setattr(study.os, "link", insert_before_link)
    with pytest.raises(study.LanguageFactorialStudyError, match="output_write"):
        study._write_private_atomic(racing, b"research\n")
    assert racing.read_bytes() == b"racing-user"


def test_private_writer_rejects_symlink_parent_and_short_write(monkeypatch, tmp_path: Path) -> None:
    real = tmp_path / "real"
    real.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(real, target_is_directory=True)
    with pytest.raises(study.LanguageFactorialStudyError, match="output_write"):
        study._write_private_atomic(alias / "result.json", b"{}\n")
    assert not (real / "result.json").exists()

    original_write = study.os.write

    def short_write(descriptor, data):
        return original_write(descriptor, data[:-1])

    monkeypatch.setattr(study.os, "write", short_write)
    target = tmp_path / "short.json"
    with pytest.raises(study.LanguageFactorialStudyError, match="output_write"):
        study._write_private_atomic(target, b"abcdef\n")
    assert not target.exists()


def test_cli_is_inert_and_authorized_selection_cli_delegates_to_owner(monkeypatch, capsys) -> None:
    result_bytes = b'{"status":"selection_mechanics_passed"}\n'
    fake_run = SimpleNamespace(
        result_bytes=result_bytes,
        result_sha256=hashlib.sha256(result_bytes).hexdigest(),
        passed=True,
    )
    monkeypatch.setattr(
        study,
        "run_source_bound_selection",
        lambda source_commit: fake_run if source_commit == "a" * 40 else pytest.fail("unexpected source"),
    )
    assert study.main([]) == 2
    assert json.loads(capsys.readouterr().out) == {"status": "language_factorial_not_executed"}
    assert study.main(["--execute-selection", "--source-commit", "a" * 40]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "passed": True,
        "result_sha256": fake_run.result_sha256,
        "status": "selection_mechanics_passed",
    }


def test_public_selection_owner_is_authorized_after_source_freeze() -> None:
    assert study.TRACKED_SELECTION_AUTHORIZED is True


def test_module_imports_only_standard_library_and_fixture_owner() -> None:
    source = Path(study.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert "subprocess" not in imported
    for forbidden in ("runtime", "requests", "httpx", "tavily", "onebot", "model_routing"):
        assert forbidden not in imported
    assert "chat_naturalness_eval" not in source
