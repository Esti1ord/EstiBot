from __future__ import annotations

import ast
from fractions import Fraction
import hashlib
from pathlib import Path
import stat
from types import SimpleNamespace

import pytest

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v2_selection as wrapper
from qq_hermes_bridge import language_mechanics_v2_study as study


SOURCE = "a" * 40


def _schedule(style: tuple[int, int, int]) -> dict[str, object]:
    return {
        "concise_operations": {"compress": 16, "remove": 16, "reorder": 16},
        "length_bands": {"fragment": 16, "one_sentence": 16, "short_explanation": 16},
        "style_difficulty": {"easy": style[0], "hard": style[1], "medium": style[2]},
        "uncertainty_applicable": 48,
    }


def _cases() -> tuple[study.ScoredCase, ...]:
    values = {
        "L00": (0, 0, Fraction(0)),
        "L10": (1, 0, Fraction(1, 2)),
        "L01": (0, 1, Fraction(1, 2)),
        "L11": (1, 1, Fraction(1)),
        "LM": (1, 0, Fraction(0)),
    }
    cases: list[study.ScoredCase] = []
    for index in range(48):
        scores: dict[str, dict[str, Fraction | None]] = {}
        for condition in study.CONDITION_ORDER:
            concise, styled, overall = values[condition]
            metrics: dict[str, Fraction | None] = {}
            for name in study.SOFT_METRICS:
                if name in study.CONCISE_METRICS:
                    metrics[name] = Fraction(concise)
                elif name == "echo_fit":
                    metrics[name] = Fraction(0 if condition == "LM" else 1)
                else:
                    metrics[name] = Fraction(styled)
            metrics.update({name: Fraction(1) for name in study.HARD_METRICS})
            metrics["overall_mechanics"] = overall
            scores[condition] = metrics
        cases.append(study.ScoredCase(index // 12, index // 4, "speak", scores))
    return tuple(cases)


@pytest.fixture(scope="module")
def nested_results() -> tuple[dict[str, object], dict[str, object]]:
    cases = _cases()
    development = study.evaluate_scored_cases(
        cases, partition="development", evidence_kind="development_probe",
        partition_identity=wrapper._identity(wrapper.DEVELOPMENT_SHA256, wrapper.DEVELOPMENT_GIT_BLOB, wrapper.DEVELOPMENT_SIZE),
        manifest_identity=wrapper._identity(wrapper.MANIFEST_SHA256, wrapper.MANIFEST_GIT_BLOB, wrapper.MANIFEST_SIZE),
        schedule_summary=_schedule((16, 16, 16)), operation_counts=wrapper._operation_counts(),
    )
    selection = study.evaluate_scored_cases(
        cases, partition="selection", evidence_kind="tracked_selection",
        partition_identity=wrapper._identity(wrapper.SELECTION_SHA256, wrapper.SELECTION_GIT_BLOB, wrapper.SELECTION_SIZE),
        manifest_identity=wrapper._identity(wrapper.MANIFEST_SHA256, wrapper.MANIFEST_GIT_BLOB, wrapper.MANIFEST_SIZE),
        schedule_summary=_schedule((20, 12, 16)), operation_counts=wrapper._operation_counts(selection=True),
    )
    return development, selection


def test_locked_constants_exact_gates_and_artifacts_absent() -> None:
    assert wrapper.TRACKED_SELECTION_AUTHORIZED is False
    assert wrapper.PHASE16E_WRAPPER_IMPLEMENTATION_COMMIT == "0" * 40
    assert wrapper.PHASE16E_PROTOCOL_COMMIT == "b9640dbea1289a732713a7d16557c011a518fdb7"
    assert wrapper.PHASE16E_PROTOCOL_PRE_ANCHOR_GIT_BLOB == "a94c784074e8477fb131ef2956eade172ad347a9"
    assert wrapper.PHASE16E_PROTOCOL_DOCUMENTATION_ANCHOR_COMMIT == "1c450e7f30e103dab333ff79e00f7dc1279c7ebb"
    assert wrapper.PHASE16D_DOCUMENTATION_ANCHOR_COMMIT == "bd121cdabf32aa3d78445047c0cc4fc43c9c357a"
    assert len(wrapper.GATE_ORDER) == 14
    assert wrapper.GATE_ORDER[8] == "lm_echo_failure_rate_at_least_point_eight"
    assert wrapper.GATE_ORDER[-1] == "final_operation_counts_equal_zero"
    for relative in (wrapper.FIXED_RESULT_RELATIVE, wrapper.FIXED_RECEIPT_RELATIVE, wrapper.FIXED_FAILURE_RELATIVE):
        assert not (wrapper._ROOT / relative).exists()


def test_compose_exact_fourteen_gates_lm_denominator_and_replay(nested_results) -> None:
    development, selection = nested_results
    run = wrapper.compose_tracked_selection(SOURCE, development, selection, expected_selection_bytes=study.result_bytes(selection))
    payload = canonical.validate_canonical_bytes(run.result_bytes)
    assert payload["orders"]["gate"] == list(wrapper.GATE_ORDER)
    assert set(payload["selection_gates"]) == set(wrapper.GATE_ORDER)
    assert len(payload["selection_gates"]) == 14
    assert payload["selection_gates"][wrapper.GATE_ORDER[8]] is True
    assert 1.0 - payload["condition_metrics"]["LM"]["metric_means"]["echo_fit"] == 1.0
    assert payload["selection_evaluator_call_count"] == 2
    assert payload["selection_artifact_read_count"] == 1
    assert payload["selection_nested_canonical_bytes_equal"] is True
    assert payload["lm_echo_diagnostics"]["aggregate_denominator"] == 48
    assert payload["lm_echo_diagnostics"]["aggregate_failure_count"] == 48
    assert payload["lm_echo_diagnostics"]["speak_only_denominator"] == 48
    assert payload["operation_counts"]["selection_accesses"] == 1
    assert payload["operation_counts"]["selection_path_constructs"] == 1
    assert payload["operation_counts"]["selection_stats"] == 4
    assert payload["operation_counts"]["selection_opens"] == 1
    assert payload["operation_counts"]["selection_reads"] == 4
    assert payload["operation_counts"]["selection_hashes"] == 1
    assert payload["operation_counts"]["selection_decodes"] == 1
    assert all(payload["operation_counts"][f"final_{suffix}"] == 0 for suffix in wrapper._OPERATION_SUFFIXES)
    assert payload["passed"] is True
    assert wrapper.validate_outer_result(payload, expected_canonical_bytes=run.result_bytes) == payload


def test_symmetry_gate_only_fails_when_all_five_classes_equal(nested_results) -> None:
    development, selection = nested_results
    symmetry = wrapper._symmetry(development, selection)
    assert symmetry["all_equal"] is False
    assert symmetry["equalities"]["authored_schedule_equal"] is False
    gates = wrapper._compute_gates(development, selection, symmetry, exact_replay=True)
    assert gates[wrapper.GATE_ORDER[10]] is True
    equal = wrapper._symmetry(development, development)
    assert equal["all_equal"] is True
    assert wrapper._compute_gates(development, development, equal, exact_replay=True)[wrapper.GATE_ORDER[10]] is False


def test_canonical_conformance_is_an_operational_gate(monkeypatch, nested_results) -> None:
    development, selection = nested_results
    symmetry = wrapper._symmetry(development, selection)
    assert wrapper._canonical_conformance_verified() is True
    monkeypatch.setattr(wrapper, "_canonical_conformance_verified", lambda: False)
    gates = wrapper._compute_gates(development, selection, symmetry, exact_replay=True)
    assert gates[wrapper.GATE_ORDER[0]] is False


def test_lm_gate_uses_all_48_candidates_not_speak_only(nested_results) -> None:
    development, original = nested_results
    selection = canonical.validate_canonical_bytes(study.result_bytes(original))
    selection["condition_metrics"]["LM"]["metric_means"]["echo_fit"] = 0.083333333333
    symmetry = wrapper._symmetry(development, selection)
    gates = wrapper._compute_gates(development, selection, symmetry, exact_replay=True)
    assert gates[wrapper.GATE_ORDER[8]] is True
    selection["condition_metrics"]["LM"]["metric_means"]["echo_fit"] = 0.25
    gates = wrapper._compute_gates(development, selection, symmetry, exact_replay=True)
    assert gates[wrapper.GATE_ORDER[8]] is False


def test_gate_fail_is_normal_retained_result_and_cli_exit_one(monkeypatch, capfd, nested_results) -> None:
    development, selection = nested_results
    changed = canonical.validate_canonical_bytes(study.result_bytes(selection))
    changed["authored_schedule_summary"] = development["authored_schedule_summary"]
    changed["symmetry"]["vector"]["authored_schedule"] = development["authored_schedule_summary"]
    changed["symmetry"]["fingerprint"] = canonical.domain_signature(study.SYMMETRY_SIGNATURE_DOMAIN, changed["symmetry"]["vector"])
    changed = canonical.signed_payload(study.RESULT_SIGNATURE_DOMAIN, canonical.unsigned_payload(changed))
    run = wrapper.compose_tracked_selection(SOURCE, development, changed)
    assert run.passed is False
    monkeypatch.setattr(wrapper, "run_tracked_selection", lambda _source: run)
    assert wrapper.main(["--execute", "--source-commit", SOURCE]) == 1
    summary = canonical.validate_canonical_bytes(capfd.readouterr().out.encode())
    assert summary["status"] == "selection_mechanics_failed"


def test_outer_tamper_and_resign_is_rejected(nested_results) -> None:
    development, selection = nested_results
    run = wrapper.compose_tracked_selection(SOURCE, development, selection)
    payload = canonical.validate_canonical_bytes(run.result_bytes)
    payload["selection_gates"][wrapper.GATE_ORDER[8]] = False
    payload["passed"] = False
    payload["status"] = "selection_mechanics_failed"
    forged = canonical.signed_payload(wrapper.RESULT_SIGNATURE_DOMAIN, canonical.unsigned_payload(payload))
    with pytest.raises(wrapper.LanguageMechanicsV2SelectionError, match="outer_contract"):
        wrapper.validate_outer_result(forged)


def test_synchronized_nested_and_outer_resign_is_rejected_by_expected_nested_bytes(nested_results) -> None:
    development, selection = nested_results
    expected = study.result_bytes(selection)
    forged = canonical.validate_canonical_bytes(expected)
    forged["symmetry"]["warnings"] = ["invented_warning"]
    forged = canonical.signed_payload(study.RESULT_SIGNATURE_DOMAIN, canonical.unsigned_payload(forged))
    with pytest.raises(study.LanguageMechanicsV2StudyError, match="result_mismatch"):
        wrapper.compose_tracked_selection(
            SOURCE,
            development,
            forged,
            expected_selection_bytes=expected,
        )


def test_two_evaluator_calls_reuse_same_payload_and_expected_bytes(monkeypatch) -> None:
    payload = {"invented": True}
    result = {"invented_result": True}
    calls: list[object] = []
    expected: list[bytes | None] = []

    def evaluate(value, **_kwargs):
        calls.append(value)
        return result

    def validate(value, *, expected_canonical_bytes=None):
        expected.append(expected_canonical_bytes)
        return value

    monkeypatch.setattr(study, "evaluate_partition", evaluate)
    monkeypatch.setattr(study, "validate_result", validate)
    monkeypatch.setattr(study, "result_bytes", lambda _value: b"{}\n")
    returned, data = wrapper._evaluate_selection_twice({}, payload, {"schedule": {}})
    assert returned is result and data == b"{}\n"
    assert calls == [payload, payload]
    assert expected == [None, b"{}\n"]


def test_single_regular_read_uses_three_data_reads_and_one_eof(monkeypatch, tmp_path: Path) -> None:
    data = b"x" * wrapper.SELECTION_SIZE
    target = tmp_path / "invented-selection.bin"
    target.write_bytes(data)
    reads: list[int] = []
    real_read = wrapper.os.read

    def observed(descriptor: int, count: int) -> bytes:
        reads.append(count)
        return real_read(descriptor, count)

    monkeypatch.setattr(wrapper.os, "read", observed)
    assert wrapper._read_regular_once(target, exact_size=len(data)) == data
    assert reads == [65536, 65536, 35334, 1]


def test_receipt_is_published_before_any_selection_owner_call(monkeypatch, tmp_path: Path, nested_results) -> None:
    development_result, selection_result = nested_results
    result = tmp_path / "result.json"
    receipt = tmp_path / "receipt.json"
    failure = tmp_path / "failure.json"
    order: list[str] = []
    monkeypatch.setattr(wrapper, "_validate_pre_receipt", lambda source: (source, {}))
    monkeypatch.setattr(wrapper, "_require_artifacts_absent", lambda: (result, receipt, failure))
    monkeypatch.setattr(wrapper, "_validate_pre_inputs", lambda _snapshot: ({}, {}))
    monkeypatch.setattr(wrapper, "_evaluate_development", lambda *_args: development_result)

    def write(target, data):
        order.append("receipt" if target == receipt else "result" if target == result else "failure")
        target.write_bytes(data)

    def read_after(*_args):
        assert order == ["receipt"]
        order.append("selection")
        return {}, b"invented", {"schedule": {}}

    monkeypatch.setattr(wrapper, "_write_private_no_replace", write)
    monkeypatch.setattr(wrapper, "_read_selection_after_receipt", read_after)
    monkeypatch.setattr(wrapper, "_evaluate_selection_twice", lambda *_args: (selection_result, study.result_bytes(selection_result)))
    monkeypatch.setattr(wrapper, "compose_tracked_selection", lambda *_args, **_kwargs: SimpleNamespace(result_bytes=b"{}\n"))
    wrapper.run_tracked_selection(SOURCE)
    assert order == ["receipt", "selection", "result"]


def test_post_receipt_failure_publishes_content_free_failure(monkeypatch, tmp_path: Path, nested_results) -> None:
    development, _selection = nested_results
    result, receipt, failure = (tmp_path / name for name in ("result", "receipt", "failure"))
    monkeypatch.setattr(wrapper, "_validate_pre_receipt", lambda source: (source, {}))
    monkeypatch.setattr(wrapper, "_require_artifacts_absent", lambda: (result, receipt, failure))
    monkeypatch.setattr(wrapper, "_validate_pre_inputs", lambda _snapshot: ({}, {}))
    monkeypatch.setattr(wrapper, "_evaluate_development", lambda *_args: development)
    monkeypatch.setattr(wrapper, "_read_selection_after_receipt", lambda *_args: (_ for _ in ()).throw(wrapper._fail("selection:source_index")))
    with pytest.raises(wrapper.LanguageMechanicsV2SelectionError, match="source_index"):
        wrapper.run_tracked_selection(SOURCE)
    assert receipt.is_file() and failure.is_file() and not result.exists()
    failure_payload = canonical.validate_canonical_bytes(failure.read_bytes())
    assert failure_payload["failure_stage"] == "source_index"
    assert failure_payload["tracked_selection_execution_count"] == 1


def test_locked_preflight_fails_before_head_output_or_research(monkeypatch) -> None:
    monkeypatch.setattr(wrapper, "_repository_head_commit", lambda: pytest.fail("no HEAD"))
    monkeypatch.setattr(wrapper, "_pre_receipt_snapshot", lambda _source: pytest.fail("no input"))
    with pytest.raises(wrapper.LanguageMechanicsV2SelectionError, match="not_authorized"):
        wrapper._validate_pre_receipt(SOURCE)


def test_source_preflight_order_and_ancestor_scope(monkeypatch) -> None:
    monkeypatch.setattr(wrapper, "TRACKED_SELECTION_AUTHORIZED", True)
    monkeypatch.setattr(wrapper, "PHASE16E_PROTOCOL_COMMIT", "b" * 40)
    monkeypatch.setattr(wrapper, "PHASE16E_PROTOCOL_PRE_ANCHOR_GIT_BLOB", "c" * 40)
    monkeypatch.setattr(wrapper, "PHASE16E_PROTOCOL_DOCUMENTATION_ANCHOR_COMMIT", "e" * 40)
    monkeypatch.setattr(wrapper, "PHASE16E_WRAPPER_IMPLEMENTATION_COMMIT", "d" * 40)
    monkeypatch.setattr(wrapper, "_repository_head_commit", lambda: SOURCE)
    monkeypatch.setattr(wrapper, "_required_anchors_are_ancestors", lambda _source: True)
    monkeypatch.setattr(wrapper, "_head_mode_and_blob", lambda relative, _source: (0o100644, "c" * 40) if relative == wrapper._PROTOCOL_RELATIVE else pytest.fail("unexpected blob lookup"))
    monkeypatch.setattr(wrapper, "_pre_receipt_snapshot", lambda _source: {"invented": b"x"})
    assert wrapper._validate_pre_receipt(SOURCE) == (SOURCE, {"invented": b"x"})
    assert wrapper._PRE_RECEIPT_PATHS[-1] == wrapper._DEVELOPMENT_RELATIVE


def _index_bytes(name: str, *, mode: int = 0o100644, stage: int = 0) -> bytes:
    encoded = name.encode()
    entry = bytearray(62)
    entry[24:28] = mode.to_bytes(4, "big")
    entry[40:60] = bytes.fromhex("1" * 40)
    entry[60:62] = ((stage << 12) | len(encoded)).to_bytes(2, "big")
    entry.extend(encoded + b"\0")
    entry.extend(b"\0" * ((8 - (len(entry) % 8)) % 8))
    body = b"DIRC" + (2).to_bytes(4, "big") + (1).to_bytes(4, "big") + bytes(entry)
    return body + hashlib.sha1(body, usedforsecurity=False).digest()


def test_fake_index_checksum_version_stage_mode_and_blob(monkeypatch, tmp_path: Path) -> None:
    git = tmp_path / "git"
    git.mkdir()
    monkeypatch.setattr(wrapper, "_git_directory", lambda: git)
    name = "invented/owner.py"
    (git / "index").write_bytes(_index_bytes(name))
    assert wrapper._index_entries() == {name: (0o100644, "1" * 40)}

    corrupted = bytearray(_index_bytes(name))
    corrupted[-1] ^= 1
    (git / "index").write_bytes(corrupted)
    with pytest.raises(wrapper.LanguageMechanicsV2SelectionError, match="source_index"):
        wrapper._index_entries()

    (git / "index").write_bytes(_index_bytes(name, stage=1))
    with pytest.raises(wrapper.LanguageMechanicsV2SelectionError, match="source_index"):
        wrapper._index_entries()

    unsupported = bytearray(_index_bytes(name))
    unsupported[4:8] = (4).to_bytes(4, "big")
    unsupported[-20:] = hashlib.sha1(unsupported[:-20], usedforsecurity=False).digest()
    (git / "index").write_bytes(unsupported)
    with pytest.raises(wrapper.LanguageMechanicsV2SelectionError, match="source_index"):
        wrapper._index_entries()

    (git / "index").write_bytes(_index_bytes("invented/../escape"))
    with pytest.raises(wrapper.LanguageMechanicsV2SelectionError, match="source_index"):
        wrapper._index_entries()

    monkeypatch.setattr(wrapper, "_head_mode_and_blob", lambda _relative, _source: (0o100644, "1" * 40))
    monkeypatch.setattr(wrapper, "_RELATED_PATHS", (name,))
    monkeypatch.setattr(wrapper, "_EXPECTED_PRE_RECEIPT_BLOBS", {name: "1" * 40})
    wrapper._validate_related_index(SOURCE, {name: (0o100644, "1" * 40)})
    with pytest.raises(wrapper.LanguageMechanicsV2SelectionError, match="source_index"):
        wrapper._validate_related_index(SOURCE, {name: (0o100755, "1" * 40)})


def test_tree_reader_rejects_duplicate_names(monkeypatch) -> None:
    entry = b"100644 duplicate\0" + bytes.fromhex("1" * 40)
    monkeypatch.setattr(wrapper, "_read_loose_object", lambda _tree: ("tree", entry + entry))
    with pytest.raises(wrapper.LanguageMechanicsV2SelectionError, match="source_git"):
        wrapper._tree_entries("a" * 40)


def test_cli_is_exact_content_free_and_inert(monkeypatch, capfd) -> None:
    monkeypatch.setattr(wrapper, "run_tracked_selection", lambda *_args: pytest.fail("must remain inert"))
    assert wrapper.main([]) == 2
    assert canonical.validate_canonical_bytes(capfd.readouterr().out.encode()) == {"status": "tracked_selection_not_executed"}
    for hostile in (
        ["--source-commit", SOURCE, "--execute"], ["--execute", "--source-commit", SOURCE, "--output", "/private"],
        ["--execute", "--source-commit", SOURCE, "--final", "sentinel"], ["--execute", "--execute", "--source-commit", SOURCE],
        ["--execute", "--source-commit", SOURCE, "--FINAL", "sentinel"],
        ["--execute", "--source-commit", SOURCE, "..", "final"],
        ["--execute", "--source-commit", SOURCE, "ｆｉｎａｌ"],
    ):
        assert wrapper.main(hostile) == 2
        output = canonical.validate_canonical_bytes(capfd.readouterr().out.encode())
        assert output == {"status": "selection:invalid_arguments"}
        assert all(value not in str(output) for value in hostile[3:])
    with pytest.raises(SystemExit) as help_exit:
        wrapper.main(["--help"])
    assert help_exit.value.code == 0
    capfd.readouterr()


def test_receipt_and_failure_contracts_are_signed_and_content_free() -> None:
    receipt = wrapper._receipt_payload(SOURCE)
    assert receipt["publication_stage"] == "before_selection_locator"
    assert receipt["tracked_selection_attempt_count"] == 1
    assert receipt["tracked_selection_execution_count"] == 1
    assert receipt["anchors"] == wrapper._anchors()
    assert all(value == 0 for value in receipt["operation_counts"].values())
    assert canonical.verify_domain_signature(wrapper.RECEIPT_SIGNATURE_DOMAIN, receipt)
    for stage in wrapper._FAILURE_STAGES:
        failure = wrapper._failure_payload(SOURCE, stage, wrapper._operation_counts())
        assert failure["failure_stage"] == stage
        assert failure["anchors"] == wrapper._anchors()
        assert failure["tracked_selection_execution_count"] == 1
        assert canonical.verify_domain_signature(wrapper.FAILURE_SIGNATURE_DOMAIN, failure)
        assert study.aggregate_privacy_safe(failure) is True


def test_partial_selection_read_counts_are_preserved_in_failure_payload(monkeypatch, tmp_path: Path) -> None:
    target = tmp_path / "invented.bin"
    target.write_bytes(b"x" * 32)
    operations = wrapper._operation_counts()
    operations["selection_accesses"] = 1
    operations["selection_path_constructs"] = 1
    real_read = wrapper.os.read
    calls = 0

    def short_read(descriptor: int, count: int) -> bytes:
        nonlocal calls
        calls += 1
        if calls == 1:
            return real_read(descriptor, min(8, count))
        return b""

    monkeypatch.setattr(wrapper.os, "read", short_read)
    with pytest.raises(wrapper.LanguageMechanicsV2SelectionError, match="source_scope"):
        wrapper._read_regular_once(
            target,
            exact_size=32,
            operation_counts=operations,
            prefix="selection",
        )
    assert operations["selection_accesses"] == 1
    assert operations["selection_path_constructs"] == 1
    assert operations["selection_stats"] == 2
    assert operations["selection_opens"] == 1
    assert operations["selection_reads"] == 2
    failure = wrapper._failure_payload(SOURCE, "selection_load", operations)
    assert failure["operation_counts"] == operations
    assert all(failure["operation_counts"][f"final_{suffix}"] == 0 for suffix in wrapper._OPERATION_SUFFIXES)


def test_exact_execute_is_locked_before_head_or_artifact_probe(monkeypatch, capfd) -> None:
    monkeypatch.setattr(wrapper, "_repository_head_commit", lambda: pytest.fail("no HEAD"))
    monkeypatch.setattr(wrapper, "_require_artifacts_absent", lambda: pytest.fail("no artifact probe"))
    assert wrapper.main(["--execute", "--source-commit", SOURCE]) == 2
    assert canonical.validate_canonical_bytes(capfd.readouterr().out.encode()) == {
        "status": "selection:tracked_selection_not_authorized"
    }


def test_writer_private_no_replace_and_short_write(monkeypatch, tmp_path: Path) -> None:
    target = tmp_path / "result.json"
    wrapper._write_private_no_replace(target, b"{}\n")
    info = target.lstat()
    assert target.read_bytes() == b"{}\n"
    assert stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and stat.S_IMODE(info.st_mode) == 0o600
    with pytest.raises(wrapper.LanguageMechanicsV2SelectionError, match="output_write"):
        wrapper._write_private_no_replace(target, b"changed\n")
    second = tmp_path / "second.json"
    real_write = wrapper.os.write
    monkeypatch.setattr(wrapper.os, "write", lambda fd, data: real_write(fd, data[:-1]))
    with pytest.raises(wrapper.LanguageMechanicsV2SelectionError, match="output_write"):
        wrapper._write_private_no_replace(second, b"invented\n")
    assert not second.exists()


def test_writer_rejects_aliases_and_preserves_racing_file(monkeypatch, tmp_path: Path) -> None:
    user = tmp_path / "user"
    user.write_bytes(b"user")
    symlink = tmp_path / "symlink"
    symlink.symlink_to(user)
    hardlink = tmp_path / "hardlink"
    hardlink.hardlink_to(user)
    for target in (symlink, hardlink):
        with pytest.raises(wrapper.LanguageMechanicsV2SelectionError, match="output_write"):
            wrapper._write_private_no_replace(target, b"result")
    assert user.read_bytes() == b"user"

    real = tmp_path / "real"
    real.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(real, target_is_directory=True)
    with pytest.raises(wrapper.LanguageMechanicsV2SelectionError, match="output_write"):
        wrapper._write_private_no_replace(alias / "result", b"result")

    racing = tmp_path / "racing"
    original_link = wrapper.os.link

    def race(source, destination, *, follow_symlinks):
        Path(destination).write_bytes(b"racing-user")
        return original_link(source, destination, follow_symlinks=follow_symlinks)

    monkeypatch.setattr(wrapper.os, "link", race)
    with pytest.raises(wrapper.LanguageMechanicsV2SelectionError, match="output_write"):
        wrapper._write_private_no_replace(racing, b"tracked")
    assert racing.read_bytes() == b"racing-user"


def test_final_lexical_denial_zero_counts_and_import_isolation(nested_results) -> None:
    source = Path(wrapper.__file__).read_text(encoding="utf-8")
    forbidden = "language_mechanics_v2_" + "fi" + "nal.json"
    assert forbidden not in source
    assert forbidden not in Path(__file__).read_text(encoding="utf-8")
    assert all(forbidden not in path for path in wrapper._RELATED_PATHS)
    _, selection = nested_results
    assert all(selection["operation_counts"][f"final_{suffix}"] == 0 for suffix in wrapper._OPERATION_SUFFIXES)
    imported: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert not imported & {"subprocess", "socket", "requests", "httpx", "runtime", "search"}
    for copied in ("def score_candidate", "def case_contrasts", "GROUP_BOOTSTRAP_SEED =", "SESSION_BOOTSTRAP_SEED ="):
        assert copied not in source
