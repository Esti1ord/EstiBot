from __future__ import annotations

import ast
import copy
import hashlib
import json
import os
from pathlib import Path
import stat

import pytest

from qq_hermes_bridge import language_realization_factorial_final as final
from qq_hermes_bridge import language_realization_factorial_fixture as fixture
from qq_hermes_bridge import language_realization_factorial_selection as selection
from qq_hermes_bridge import language_realization_factorial_study as study


ROOT = Path(__file__).resolve().parent.parent
DEVELOPMENT = ROOT / study.DEVELOPMENT_RELATIVE
SELECTION_RESULT = ROOT / selection.FIXED_RESULT_RELATIVE
REAL_FINAL_BASENAME = "language_realization_factorial_" + "fi" + "nal.json"
REAL_FINAL_PARENT = str(ROOT / "tests" / "fixtures")


def invented_payload() -> dict[str, object]:
    return copy.deepcopy(json.loads(DEVELOPMENT.read_text(encoding="utf-8")))


def summary(prefix: str) -> dict[str, object]:
    return {
        "partition": "final" if prefix == "fin" else prefix,
        "case_count": 48,
        "group_count": 4,
        "session_count": 12,
        "template_fingerprints": [f"{prefix}-template-{index}" for index in range(12)],
        "wording_fingerprints": [f"{prefix}-wording-{index}" for index in range(48)],
        "semantic_fingerprints": [f"{prefix}-semantic-{index}" for index in range(48)],
    }


def access_counts() -> dict[str, int]:
    counts = final._zero_access_counts()
    for name in final._AUTHORIZED_COUNT_FIELDS:
        counts[name] = 1
    return counts


def selection_evidence() -> final.SelectionEvidence:
    data = SELECTION_RESULT.read_bytes()
    return final.SelectionEvidence(
        result_bytes=data,
        result_sha256=hashlib.sha256(data).hexdigest(),
        payload=json.loads(data),
        development_summary=summary("development"),
        selection_summary=summary("selection"),
    )


def composition_context(monkeypatch) -> final.FinalCompositionContext:
    monkeypatch.setattr(final, "PHASE15E_FINAL_IMPLEMENTATION_COMMIT", "b" * 40)
    return final.FinalCompositionContext(
        source_commit="a" * 40,
        selection_result_sha256=final.AUTHORITATIVE_SELECTION_RESULT_SHA256,
        final_expected_sha256=final.AUTHORITATIVE_FINAL_SHA256,
        final_observed_sha256=final.AUTHORITATIVE_FINAL_SHA256,
        final_expected_size=final.AUTHORITATIVE_FINAL_SIZE,
        final_observed_size=final.AUTHORITATIVE_FINAL_SIZE,
        final_expected_blob_id="c" * 40,
        final_observed_blob_id="c" * 40,
        access_counts=access_counts(),
        development_summary=summary("development"),
        selection_summary=summary("selection"),
    )


def score_invented(monkeypatch) -> tuple[tuple[study.ScoredCase, ...], dict[str, object]]:
    monkeypatch.setattr(fixture, "validate_partition", lambda *_a, **_k: summary("fin"))
    return final._score_final_payload(invented_payload())


def write_loader_target(tmp_path: Path, data: bytes, name: str = "invented.json") -> tuple[int, str, str]:
    target = tmp_path / name
    target.write_bytes(data)
    target.chmod(0o600)
    directory_fd = os.open(tmp_path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    return directory_fd, hashlib.sha256(data).hexdigest(), final._git_blob_id(data)


@pytest.fixture(autouse=True)
def forbid_global_real_final_probe(monkeypatch):
    for method_name in ("stat", "lstat", "exists", "resolve", "open", "read_bytes", "read_text"):
        original = getattr(Path, method_name)

        def guarded(path, *args, _original=original, **kwargs):
            if path.name == REAL_FINAL_BASENAME:
                pytest.fail("repository real final Path probe is forbidden")
            return _original(path, *args, **kwargs)

        monkeypatch.setattr(Path, method_name, guarded)

    original_open = final.os.open

    def guarded_open(path, *args, **kwargs):
        raw = os.fspath(path)
        rendered = os.fsdecode(raw)
        if (
            rendered == REAL_FINAL_BASENAME
            or rendered == REAL_FINAL_PARENT
            or rendered.endswith("/" + REAL_FINAL_BASENAME)
        ):
            pytest.fail("repository real final open is forbidden")
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(final.os, "open", guarded_open)
    original_blob = selection._head_mode_and_blob

    def guarded_blob(relative, source):
        if relative == "/".join(("tests", "fixtures", REAL_FINAL_BASENAME)):
            pytest.fail("repository real final HEAD blob lookup is forbidden")
        return original_blob(relative, source)

    monkeypatch.setattr(selection, "_head_mode_and_blob", guarded_blob)


def test_constants_keep_locked_implementation_and_exact_protocol() -> None:
    assert final.PHASE15E_PROTOCOL_COMMIT == "beb71cf8b88b8f364e220ab28a6aef9295f799eb"
    assert final.PHASE15D_SELECTION_SOURCE_COMMIT == "fc5b281367b17dcab64066655b62abdc537840be"
    assert final.PHASE15D_SELECTION_EVIDENCE_COMMIT == "b364106b5cf17cdae77fc106276c7aeb3185f0c3"
    assert final.PHASE15D_SELECTION_EVIDENCE_ANCHOR_COMMIT == "518f611588278eac1c669c9c59fe214272b5fbc9"
    assert final.AUTHORITATIVE_SELECTION_RESULT_SHA256 == "84aeda440a479fd577410994098a32882766a1a33938507089a1ca23017cef87"
    assert final.AUTHORITATIVE_FINAL_SHA256 == "452be7aa2e0b6ec7fe0d94c6d39124f8671dd42f11d1ea2758c38bdb4943d9e3"
    assert final.AUTHORITATIVE_FINAL_SIZE == 135965
    assert final.PHASE15E_FINAL_IMPLEMENTATION_COMMIT == "0" * 40
    assert final.TRACKED_FINAL_AUTHORIZED is False


def test_fixed_execution_artifacts_are_absent_before_source_freeze() -> None:
    assert not (ROOT / final.FIXED_RESULT_RELATIVE).exists()
    assert not (ROOT / final.FIXED_EXECUTION_RECEIPT_RELATIVE).exists()
    assert not (ROOT / final.FIXED_FAILURE_RELATIVE).exists()


def test_default_help_and_locked_execute_are_inert(monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        final,
        "run_tracked_final",
        lambda *_a, **_k: pytest.fail("locked CLI must not enter final owner"),
    )
    assert final.main([]) == 2
    assert json.loads(capsys.readouterr().out) == {"status": "tracked_final_not_executed"}
    assert final.main(["--help"]) == 0
    assert "--execute --source-commit" in capsys.readouterr().out
    assert final.main(["--execute", "--source-commit", "a" * 40]) == 2
    assert json.loads(capsys.readouterr().out) == {
        "status": "language_factorial_final:tracked_final_not_authorized"
    }


@pytest.mark.parametrize(
    "args",
    [
        ["--execute"],
        ["--source-commit", "a" * 40, "--execute"],
        ["--execute", "--execute", "--source-commit", "a" * 40],
        ["--execute", "--source-commit", "A" * 40],
        ["--execute", "--source-commit", "a" * 40, "--output", "/private"],
        ["--partition", "final"],
    ],
)
def test_cli_rejects_every_override_without_echo(args, capsys) -> None:
    assert final.main(args) == 2
    output = capsys.readouterr().out
    assert json.loads(output) == {"status": "language_factorial_final:invalid_arguments"}
    assert "/private" not in output


def test_locked_public_owner_fails_before_source_or_output_probe(monkeypatch) -> None:
    for name in (
        "_repository_head_commit",
        "_commit_tree_and_parents",
        "_git_directory",
    ):
        monkeypatch.setattr(study, name, lambda *_a, **_k: pytest.fail("source probe"))
    monkeypatch.setattr(final, "_require_execution_artifacts_absent", lambda: pytest.fail("output probe"))
    with pytest.raises(final.LanguageFactorialFinalError, match="tracked_final_not_authorized"):
        final.run_tracked_final("a" * 40)


def test_source_scope_excludes_real_final_and_preflight_never_looks_up_final_blob(monkeypatch) -> None:
    assert all(not relative.endswith(REAL_FINAL_BASENAME) for relative in final._SOURCE_BOUND_PATHS)
    calls: list[tuple[str, str]] = []
    monkeypatch.setattr(final, "TRACKED_FINAL_AUTHORIZED", True)
    monkeypatch.setattr(final, "PHASE15E_FINAL_IMPLEMENTATION_COMMIT", "b" * 40)
    monkeypatch.setattr(study, "_repository_head_commit", lambda: "a" * 40)
    monkeypatch.setattr(final, "_required_anchors_are_ancestors", lambda _source: True)
    monkeypatch.setattr(final, "_source_scope_is_clean", lambda _source: True)

    def blob(relative: str, source: str):
        calls.append((relative, source))
        if relative == final.SELECTION_RESULT_RELATIVE:
            return 0o100644, "d" * 40
        return 0o100644, "c" * 40

    monkeypatch.setattr(selection, "_head_mode_and_blob", blob)
    source = final._validate_source_before_final_probe("a" * 40)
    assert source == final.SourcePreflight("a" * 40)
    assert all(not relative.endswith(REAL_FINAL_BASENAME) for relative, _source in calls)


def test_final_blob_lookup_occurs_once_only_inside_receipt_authorized_loader(monkeypatch, tmp_path: Path) -> None:
    data = final._canonical_bytes({"partition": "final", "value": "invented"})
    directory_fd, digest, blob_id = write_loader_target(tmp_path, data)
    receipt_durable = True
    calls: list[tuple[str, str]] = []

    def lookup(relative: str, source: str):
        assert receipt_durable is True
        calls.append((relative, source))
        return 0o100644, blob_id

    monkeypatch.setattr(selection, "_head_mode_and_blob", lookup)
    counters = final._zero_access_counts()
    final_relative, _basename = final._authorized_final_locator(
        counters, _receipt_capability=final._RECEIPT_DURABLE_TOKEN
    )
    try:
        evidence = final._load_authorized_final_from_dirfd(
            directory_fd,
            "invented.json",
            expected_size=len(data),
            expected_sha256=digest,
            source_relative=final_relative,
            source_commit="a" * 40,
            counters=counters,
            _receipt_capability=final._RECEIPT_DURABLE_TOKEN,
        )
    finally:
        os.close(directory_fd)
    assert evidence.observed_blob_id == blob_id
    assert calls == [(final_relative, "a" * 40)]


@pytest.mark.parametrize("mismatch", ["helper", "selection_result", "scope", "ancestor"])
def test_source_preflight_fails_closed_on_provenance_mismatch(monkeypatch, mismatch: str) -> None:
    monkeypatch.setattr(final, "TRACKED_FINAL_AUTHORIZED", True)
    monkeypatch.setattr(final, "PHASE15E_FINAL_IMPLEMENTATION_COMMIT", "b" * 40)
    monkeypatch.setattr(study, "_repository_head_commit", lambda: "a" * 40)
    monkeypatch.setattr(final, "_required_anchors_are_ancestors", lambda _source: mismatch != "ancestor")
    monkeypatch.setattr(final, "_source_scope_is_clean", lambda _source: mismatch != "scope")

    def blob(relative: str, source: str):
        if relative == final.SELECTION_RESULT_RELATIVE:
            return 0o100644, ("e" if mismatch == "selection_result" and source == "a" * 40 else "d") * 40
        if mismatch == "helper" and source == final.PHASE15D_SELECTION_SOURCE_COMMIT:
            return 0o100644, "f" * 40
        return 0o100644, "c" * 40

    monkeypatch.setattr(selection, "_head_mode_and_blob", blob)
    with pytest.raises(final.LanguageFactorialFinalError):
        final._validate_source_before_final_probe("a" * 40)


def test_selection_result_is_deeply_validated_without_final_input() -> None:
    data = SELECTION_RESULT.read_bytes()
    payload = final._validate_selection_result_bytes(data)
    assert payload["status"] == "selection_mechanics_passed"
    assert payload["selection_gates"] == {name: True for name in study.SELECTION_GATE_ORDER}
    assert payload["tracked_selection_execution_count"] == 1
    for name in selection._FINAL_ZERO_FIELDS:
        assert payload[name] == 0


def test_selection_evidence_preflight_completes_under_global_final_spies() -> None:
    source = final.SourcePreflight(study._repository_head_commit())
    evidence = final._load_selection_evidence_after_source(source)
    assert evidence.result_sha256 == final.AUTHORITATIVE_SELECTION_RESULT_SHA256
    assert evidence.payload["status"] == "selection_mechanics_passed"


def test_synchronized_selection_result_tamper_is_rejected(monkeypatch) -> None:
    payload = json.loads(SELECTION_RESULT.read_bytes())
    payload["selection_gates"][study.SELECTION_GATE_ORDER[3]] = False
    payload["replay_signature_sha256"] = selection._outer_signature(payload)
    data = selection._canonical_bytes(payload)
    monkeypatch.setattr(final, "AUTHORITATIVE_SELECTION_RESULT_SHA256", hashlib.sha256(data).hexdigest())
    with pytest.raises(final.LanguageFactorialFinalError, match="selection_result_contract"):
        final._validate_selection_result_bytes(data)


def test_authorized_loader_uses_exact_single_operations_and_zero_target_probes(
    monkeypatch, tmp_path: Path
) -> None:
    data = final._canonical_bytes({"partition": "final", "value": "invented"})
    directory_fd, digest, blob_id = write_loader_target(tmp_path, data)
    reads: list[int] = []
    original_read = final.os.read

    def read_once(fd, size):
        reads.append(size)
        return original_read(fd, size)

    monkeypatch.setattr(final.os, "read", read_once)
    try:
        evidence = final._load_authorized_final_from_dirfd(
            directory_fd,
            "invented.json",
            expected_size=len(data),
            expected_sha256=digest,
            expected_blob_id=blob_id,
            counters=final._zero_access_counts(),
            _receipt_capability=final._RECEIPT_DURABLE_TOKEN,
        )
    finally:
        os.close(directory_fd)
    assert evidence.payload == {"partition": "final", "value": "invented"}
    assert reads == [len(data) + 1]
    assert all(evidence.access_counts[name] == 1 for name in final._AUTHORIZED_COUNT_FIELDS)
    assert all(
        evidence.access_counts[name] == 0
        for name in (*final._TARGET_PROBE_ZERO_FIELDS, *final._BYPASS_ZERO_FIELDS)
    )


def test_loader_without_durable_receipt_capability_fails_before_any_operation(
    monkeypatch, tmp_path: Path
) -> None:
    counters = final._zero_access_counts()
    with pytest.raises(final.LanguageFactorialFinalError, match="final_locator_contract"):
        final._authorized_final_locator(counters)
    with pytest.raises(final.LanguageFactorialFinalError, match="final_parent_contract"):
        final._open_final_parent_directory(counters)
    assert counters == final._zero_access_counts()
    directory_fd = os.open(tmp_path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    monkeypatch.setattr(final.os, "read", lambda *_a: pytest.fail("no read"))
    monkeypatch.setattr(selection, "_head_mode_and_blob", lambda *_a: pytest.fail("no lookup"))
    try:
        with pytest.raises(final.LanguageFactorialFinalError, match="final_loader_contract"):
            final._load_authorized_final_from_dirfd(
                directory_fd,
                "invented.json",
                expected_size=1,
                expected_sha256="0" * 64,
                expected_blob_id="0" * 40,
                counters=counters,
            )
    finally:
        os.close(directory_fd)
    assert counters == final._zero_access_counts()


@pytest.mark.parametrize("kind", ["size", "hash", "blob", "canonical", "utf8", "duplicate", "nan"])
def test_authorized_loader_rejects_hostile_bytes(monkeypatch, tmp_path: Path, kind: str) -> None:
    if kind == "canonical":
        data = b'{"partition": "final"}\n'
    elif kind == "utf8":
        data = b"\xff\n"
    elif kind == "duplicate":
        data = b'{"a":1,"a":2}\n'
    elif kind == "nan":
        data = b'{"a":NaN}\n'
    else:
        data = final._canonical_bytes({"partition": "final", "value": "invented"})
    directory_fd, digest, blob_id = write_loader_target(tmp_path, data)
    expected_size = len(data) + 1 if kind == "size" else len(data)
    expected_hash = "0" * 64 if kind == "hash" else digest
    expected_blob = "0" * 40 if kind == "blob" else blob_id
    try:
        with pytest.raises(final.LanguageFactorialFinalError):
            final._load_authorized_final_from_dirfd(
                directory_fd,
                "invented.json",
                expected_size=expected_size,
                expected_sha256=expected_hash,
                expected_blob_id=expected_blob,
                counters=final._zero_access_counts(),
                _receipt_capability=final._RECEIPT_DURABLE_TOKEN,
            )
    finally:
        os.close(directory_fd)


def test_authorized_loader_rejects_symlink_hardlink_executable_and_short_read(monkeypatch, tmp_path: Path) -> None:
    data = final._canonical_bytes({"partition": "final", "value": "invented"})
    source = tmp_path / "source.json"
    source.write_bytes(data)
    source.chmod(0o600)
    (tmp_path / "alias.json").symlink_to(source)
    os.link(source, tmp_path / "linked.json")
    executable = tmp_path / "executable.json"
    executable.write_bytes(data)
    executable.chmod(0o700)
    directory_fd = os.open(tmp_path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    digest = hashlib.sha256(data).hexdigest()
    blob_id = final._git_blob_id(data)
    try:
        for name in ("alias.json", "linked.json", "executable.json"):
            with pytest.raises(final.LanguageFactorialFinalError):
                final._load_authorized_final_from_dirfd(
                    directory_fd,
                    name,
                    expected_size=len(data),
                    expected_sha256=digest,
                    expected_blob_id=blob_id,
                    counters=final._zero_access_counts(),
                    _receipt_capability=final._RECEIPT_DURABLE_TOKEN,
                )
        short = tmp_path / "short.json"
        short.write_bytes(data)
        short.chmod(0o600)
        original_read = final.os.read
        monkeypatch.setattr(final.os, "read", lambda fd, size: original_read(fd, max(1, size - 2)))
        with pytest.raises(final.LanguageFactorialFinalError, match="final_size"):
            final._load_authorized_final_from_dirfd(
                directory_fd,
                "short.json",
                expected_size=len(data),
                expected_sha256=digest,
                expected_blob_id=blob_id,
                counters=final._zero_access_counts(),
                _receipt_capability=final._RECEIPT_DURABLE_TOKEN,
            )
    finally:
        os.close(directory_fd)


def test_frozen_helpers_are_delegated_and_final_result_passes(monkeypatch) -> None:
    monkeypatch.setattr(final, "PHASE15E_FINAL_IMPLEMENTATION_COMMIT", "b" * 40)
    monkeypatch.setattr(fixture, "validate_partition", lambda *_a, **_k: summary("fin"))
    calls = {name: 0 for name in ("score", "condition", "contrast", "group", "session", "gates")}
    originals = {
        "score": study._score_candidate,
        "condition": study._condition_metrics,
        "contrast": study._contrast_means,
        "group": study._bootstrap_group,
        "session": study._bootstrap_hierarchical_session,
        "gates": study._selection_gates,
    }

    def wrap(name):
        def inner(*args, **kwargs):
            calls[name] += 1
            return originals[name](*args, **kwargs)
        return inner

    monkeypatch.setattr(study, "_score_candidate", wrap("score"))
    monkeypatch.setattr(study, "_condition_metrics", wrap("condition"))
    monkeypatch.setattr(study, "_contrast_means", wrap("contrast"))
    monkeypatch.setattr(study, "_bootstrap_group", wrap("group"))
    monkeypatch.setattr(study, "_bootstrap_hierarchical_session", wrap("session"))
    monkeypatch.setattr(study, "_selection_gates", wrap("gates"))
    cases, final_summary = final._score_final_payload(invented_payload())
    context = composition_context(monkeypatch)
    payload = final._build_result_payload(cases, final_summary, context)
    assert payload["final_passed"] is True
    assert payload["final_gates"] == {name: True for name in final.FINAL_GATE_ORDER}
    assert payload["case_count"] == 48
    assert payload["candidate_count"] == 240
    assert payload["case_level_contrast_means"]["interaction"] < 0.0
    assert "interaction" not in payload["final_gates"]
    assert calls["score"] == 240
    for name in ("condition", "contrast", "group", "session", "gates"):
        assert calls[name] >= 1


def test_lm_changes_only_safe_vs_mimic_not_factorial_main_effects(monkeypatch) -> None:
    cases, _summary = score_invented(monkeypatch)
    original = study._contrast_means(cases)
    changed: list[study.ScoredCase] = []
    for case in cases:
        scores = {condition: dict(values) for condition, values in case.scores.items()}
        scores["LM"]["overall_mechanics"] = max(0.0, scores["LM"]["overall_mechanics"] - 0.1)
        changed.append(
            study.ScoredCase(
                group_key=case.group_key,
                session_key=case.session_key,
                target_decision=case.target_decision,
                scores=scores,
            )
        )
    updated = study._contrast_means(changed)
    assert updated["concise_main"] == original["concise_main"]
    assert updated["style_main"] == original["style_main"]
    assert updated["interaction"] == original["interaction"]
    assert updated["safe_vs_mimic"] > original["safe_vs_mimic"]


def test_gate_failure_is_retained_and_interaction_is_not_a_gate(monkeypatch) -> None:
    monkeypatch.setattr(final, "PHASE15E_FINAL_IMPLEMENTATION_COMMIT", "b" * 40)
    cases, final_summary = score_invented(monkeypatch)
    original = study._selection_gates

    def failed(*args, **kwargs):
        gates = original(*args, **kwargs)
        gates["style_main_positive_with_group_lower_above_zero"] = False
        return gates

    monkeypatch.setattr(study, "_selection_gates", failed)
    payload = final._build_result_payload(cases, final_summary, composition_context(monkeypatch))
    assert payload["final_passed"] is False
    assert payload["status"] == "final_mechanics_failed"
    assert payload["final_gates"]["style_main_positive_with_group_lower_above_zero"] is False
    assert payload["case_level_contrast_means"]["interaction"] < 0.0


def test_partition_overlap_fails_only_exact_identity_gate(monkeypatch) -> None:
    monkeypatch.setattr(final, "PHASE15E_FINAL_IMPLEMENTATION_COMMIT", "b" * 40)
    cases, final_summary = score_invented(monkeypatch)
    context = composition_context(monkeypatch)
    overlapping = dict(context.development_summary)
    overlapping["template_fingerprints"] = list(final_summary["template_fingerprints"])
    context = final.FinalCompositionContext(
        source_commit=context.source_commit,
        selection_result_sha256=context.selection_result_sha256,
        final_expected_sha256=context.final_expected_sha256,
        final_observed_sha256=context.final_observed_sha256,
        final_expected_size=context.final_expected_size,
        final_observed_size=context.final_observed_size,
        final_expected_blob_id=context.final_expected_blob_id,
        final_observed_blob_id=context.final_observed_blob_id,
        access_counts=context.access_counts,
        development_summary=overlapping,
        selection_summary=context.selection_summary,
    )
    payload = final._build_result_payload(cases, final_summary, context)
    assert payload["final_passed"] is False
    assert payload["final_gates"]["exact_final_identity_and_partition_isolation"] is False
    assert all(
        value is True
        for name, value in payload["final_gates"].items()
        if name != "exact_final_identity_and_partition_isolation"
    )


def test_synchronized_result_tamper_and_resign_is_rejected(monkeypatch) -> None:
    monkeypatch.setattr(final, "PHASE15E_FINAL_IMPLEMENTATION_COMMIT", "b" * 40)
    cases, final_summary = score_invented(monkeypatch)
    context = composition_context(monkeypatch)
    payload = final._build_result_payload(cases, final_summary, context)
    result_bytes = final._canonical_bytes(payload)
    run = final.LanguageFactorialFinalRun(
        result_bytes=result_bytes,
        result_sha256=hashlib.sha256(result_bytes).hexdigest(),
        replay_signature_sha256=payload["replay_signature_sha256"],
        source_commit="a" * 40,
        passed=True,
        cases=cases,
        final_summary=final_summary,
        context=context,
    )
    forged = json.loads(run.result_bytes)
    forged["condition_metrics"]["L11"]["metric_means"]["overall_mechanics"] = 0.99
    forged["replay_signature_sha256"] = final._signature(forged)
    forged_bytes = final._canonical_bytes(forged)
    with pytest.raises(final.LanguageFactorialFinalError, match="run_contract"):
        final.LanguageFactorialFinalRun(
            result_bytes=forged_bytes,
            result_sha256=hashlib.sha256(forged_bytes).hexdigest(),
            replay_signature_sha256=forged["replay_signature_sha256"],
            source_commit="a" * 40,
            passed=True,
            cases=cases,
            final_summary=final_summary,
            context=context,
        )


def test_result_is_aggregate_only_and_zero_external(monkeypatch) -> None:
    monkeypatch.setattr(final, "PHASE15E_FINAL_IMPLEMENTATION_COMMIT", "b" * 40)
    cases, final_summary = score_invented(monkeypatch)
    payload = final._build_result_payload(cases, final_summary, composition_context(monkeypatch))
    rendered = final._canonical_bytes(payload).decode("ascii")
    first_case = invented_payload()["cases"][0]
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
    for name in final._ZERO_CALL_FIELDS:
        assert payload[name] == 0
    assert payload["real_chat_used"] is False
    assert payload["human_preference_evidence"] is False
    assert payload["model_generated_evidence"] is False


def test_receipt_has_all_preopen_counts_zero_and_failure_is_content_free(monkeypatch) -> None:
    monkeypatch.setattr(final, "PHASE15E_FINAL_IMPLEMENTATION_COMMIT", "b" * 40)
    source = final.SourcePreflight("a" * 40)
    receipt = final._receipt_payload(source)
    assert receipt["final_execution_attempt_count"] == 1
    assert receipt["final_open_authorized"] is True
    for name in final._ALL_ACCESS_FIELDS:
        assert receipt[name] == 0
    failure = final._failure_payload(source, "final_load", final._zero_access_counts())
    rendered = final._canonical_bytes(failure).decode("ascii")
    assert failure["failure_stage"] == "final_load"
    assert "exception" not in rendered.lower()
    assert "/home/" not in rendered


def test_receipt_existing_permanently_blocks_retry(tmp_path: Path, monkeypatch) -> None:
    receipt = tmp_path / "receipt.json"
    receipt.write_bytes(b"reserved")
    monkeypatch.setattr(final, "_fixed_execution_receipt_path", lambda: receipt)
    monkeypatch.setattr(final, "_fixed_result_path", lambda: tmp_path / "result.json")
    monkeypatch.setattr(final, "_fixed_failure_path", lambda: tmp_path / "failure.json")
    with pytest.raises(final.LanguageFactorialFinalError, match="already_attempted"):
        final._require_execution_artifacts_absent()


def test_run_publishes_durable_receipt_before_final_loader(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(final, "PHASE15E_FINAL_IMPLEMENTATION_COMMIT", "b" * 40)
    source = final.SourcePreflight("a" * 40)
    evidence = selection_evidence()
    result_target = tmp_path / "result.json"
    receipt_target = tmp_path / "receipt.json"
    failure_target = tmp_path / "failure.json"
    monkeypatch.setattr(final, "_validate_source_before_final_probe", lambda _source: source)
    monkeypatch.setattr(final, "_load_selection_evidence_after_source", lambda _source: evidence)
    monkeypatch.setattr(
        final,
        "_require_execution_artifacts_absent",
        lambda: (result_target, receipt_target, failure_target),
    )
    parent_fd = os.open(tmp_path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    def open_parent(counters, *, _receipt_capability):
        assert _receipt_capability is final._RECEIPT_DURABLE_TOKEN
        assert receipt_target.exists()
        assert order == ["receipt.json"]
        counters["final_parent_path_construction_count"] = 1
        counters["final_parent_dir_open_count"] = 1
        order.append("parent")
        return os.dup(parent_fd)

    monkeypatch.setattr(final, "_open_final_parent_directory", open_parent)
    payload = invented_payload()
    load = final.FinalLoadEvidence(
        payload=payload,
        expected_size=final.AUTHORITATIVE_FINAL_SIZE,
        observed_size=final.AUTHORITATIVE_FINAL_SIZE,
        expected_sha256=final.AUTHORITATIVE_FINAL_SHA256,
        observed_sha256=final.AUTHORITATIVE_FINAL_SHA256,
        expected_blob_id="c" * 40,
        observed_blob_id="c" * 40,
        access_counts=access_counts(),
        _capability=final._FINAL_LOAD_TOKEN,
    )
    order: list[str] = []
    original_writer = final._write_private_no_replace

    def writer(target: Path, data: bytes) -> None:
        original_writer(target, data)
        order.append(target.name)

    def loader(*_args, **_kwargs):
        assert receipt_target.exists()
        assert order == ["receipt.json", "parent"]
        order.append("loader")
        return load

    monkeypatch.setattr(final, "_write_private_no_replace", writer)
    monkeypatch.setattr(final, "_load_authorized_final_from_dirfd", loader)
    monkeypatch.setattr(fixture, "validate_partition", lambda *_a, **_k: summary("fin"))
    try:
        run = final.run_tracked_final("a" * 40)
    finally:
        os.close(parent_fd)
    assert run.passed is True
    assert order == ["receipt.json", "parent", "loader", "result.json"]
    assert receipt_target.exists()
    assert result_target.exists()
    assert not failure_target.exists()


def test_post_receipt_loader_failure_is_content_free_and_permanently_retained(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(final, "PHASE15E_FINAL_IMPLEMENTATION_COMMIT", "b" * 40)
    source = final.SourcePreflight("a" * 40)
    result_target = tmp_path / "result.json"
    receipt_target = tmp_path / "receipt.json"
    failure_target = tmp_path / "failure.json"
    monkeypatch.setattr(final, "_validate_source_before_final_probe", lambda _source: source)
    monkeypatch.setattr(final, "_load_selection_evidence_after_source", lambda _source: selection_evidence())
    monkeypatch.setattr(
        final,
        "_require_execution_artifacts_absent",
        lambda: (result_target, receipt_target, failure_target),
    )
    parent_fd = os.open(tmp_path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    def open_parent(counters, *, _receipt_capability):
        assert _receipt_capability is final._RECEIPT_DURABLE_TOKEN
        assert receipt_target.exists()
        counters["final_parent_path_construction_count"] = 1
        counters["final_parent_dir_open_count"] = 1
        return os.dup(parent_fd)

    monkeypatch.setattr(final, "_open_final_parent_directory", open_parent)

    def fail_loader(*_args, **kwargs):
        assert receipt_target.exists()
        kwargs["counters"]["final_path_construction_count"] = 1
        kwargs["counters"]["final_partition_access_count"] = 1
        raise RuntimeError("private final fragment")

    monkeypatch.setattr(final, "_load_authorized_final_from_dirfd", fail_loader)
    try:
        with pytest.raises(final.LanguageFactorialFinalError, match="final_load"):
            final.run_tracked_final("a" * 40)
    finally:
        os.close(parent_fd)
    assert receipt_target.exists()
    assert failure_target.exists()
    assert not result_target.exists()
    rendered = failure_target.read_text(encoding="ascii")
    assert "private final fragment" not in rendered
    assert json.loads(rendered)["final_execution_attempt_count"] == 1


def test_final_partition_schema_failure_never_uses_an_alternate_scorer(monkeypatch) -> None:
    monkeypatch.setattr(
        fixture,
        "validate_partition",
        lambda *_a, **_k: (_ for _ in ()).throw(fixture.LanguageFactorialFixtureError("fixed")),
    )
    monkeypatch.setattr(study, "_score_candidate", lambda *_a, **_k: pytest.fail("scorer must not run"))
    with pytest.raises(final.LanguageFactorialFinalError, match="final_partition"):
        final._score_final_payload({"partition": "final"})


def test_private_writer_is_0600_no_replace_and_rejects_symlink_hardlink(monkeypatch, tmp_path: Path) -> None:
    target = tmp_path / "result.json"
    final._write_private_no_replace(target, b"{}\n")
    info = target.lstat()
    assert stat.S_ISREG(info.st_mode)
    assert stat.S_IMODE(info.st_mode) == 0o600
    assert info.st_nlink == 1
    with pytest.raises(final.LanguageFactorialFinalError):
        final._write_private_no_replace(target, b"new\n")
    assert target.read_bytes() == b"{}\n"
    existing = tmp_path / "existing.json"
    existing.write_bytes(b"user")
    symlink = tmp_path / "symlink.json"
    symlink.symlink_to(existing)
    hardlink = tmp_path / "hardlink.json"
    os.link(existing, hardlink)
    for unsafe in (symlink, hardlink):
        with pytest.raises(final.LanguageFactorialFinalError):
            final._write_private_no_replace(unsafe, b"research\n")
    assert existing.read_bytes() == b"user"


def test_private_writer_rejects_race_and_short_write(monkeypatch, tmp_path: Path) -> None:
    racing = tmp_path / "racing.json"
    original_link = selection.os.link

    def insert_before_link(source, destination, **kwargs):
        Path(destination).write_bytes(b"racing-user")
        return original_link(source, destination, **kwargs)

    monkeypatch.setattr(selection.os, "link", insert_before_link)
    with pytest.raises(final.LanguageFactorialFinalError):
        final._write_private_no_replace(racing, b"research\n")
    assert racing.read_bytes() == b"racing-user"
    monkeypatch.setattr(selection.os, "link", original_link)
    original_write = selection.os.write
    monkeypatch.setattr(selection.os, "write", lambda fd, data: original_write(fd, data[:-1]))
    short = tmp_path / "short.json"
    with pytest.raises(final.LanguageFactorialFinalError):
        final._write_private_no_replace(short, b"abcdef\n")
    assert not short.exists()


def test_private_writer_rejects_symlinked_parent(tmp_path: Path) -> None:
    real = tmp_path / "real"
    real.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(real, target_is_directory=True)
    with pytest.raises(final.LanguageFactorialFinalError):
        final._write_private_no_replace(alias / "result.json", b"{}\n")
    assert not (real / "result.json").exists()


def test_module_imports_no_runtime_external_or_alternate_scorer() -> None:
    source = Path(final.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    for forbidden in (
        "subprocess",
        "threading",
        "requests",
        "httpx",
        "runtime",
        "tavily",
        "onebot",
        "model_routing",
        "search",
    ):
        assert forbidden not in imported
    assert "def _score_candidate" not in source
    assert "def _contrast_means" not in source
    assert "def _bootstrap_group" not in source
    assert "def _bootstrap_hierarchical_session" not in source
