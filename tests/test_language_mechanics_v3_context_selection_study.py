from __future__ import annotations

import inspect

import pytest

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v3_context_selection_study as selection
from qq_hermes_bridge import language_mechanics_v3_context_study as base


SOURCE = "4" * 40


def _nested(*, source: str = SOURCE, fingerprint: str = "5" * 64) -> dict[str, object]:
    payload: dict[str, object] = {
        "schema": base.RESULT_SCHEMA,
        "schema_version": 1,
        "binding": base.SELECTION_BINDING,
        "source_commit": source,
        "condition_metrics": {"invented": True},
        "contrasts": {"invented": True},
        "bootstrap": {"invented": True},
        "leave_one_group_out": {"invented": True},
        "schedules": {"invented": True},
        "inventory_digests": {"invented": "6" * 64},
        "aggregate_symmetry_fingerprint": fingerprint,
        "development_gate_order": list(base.DEVELOPMENT_GATE_ORDER),
        "development_gates": {name: True for name in base.DEVELOPMENT_GATE_ORDER},
        "zero_counts": {key: 0 for key in base.ZERO_COUNT_KEYS},
        "false_claims": {key: False for key in base.FALSE_CLAIM_KEYS},
    }
    return canonical.signed_payload(base.RESULT_SIGNATURE_DOMAINS[base.SELECTION_BINDING], payload)


@pytest.fixture
def nested_validator(monkeypatch: pytest.MonkeyPatch):
    def validate(data: object, *, expected_binding: object = None, expected_canonical_bytes: object = None):
        assert type(data) is bytes
        payload = canonical.validate_canonical_bytes(data)
        assert expected_binding == base.SELECTION_BINDING
        if expected_canonical_bytes is not None:
            assert expected_canonical_bytes == data
        assert type(payload) is dict
        return payload

    monkeypatch.setattr(base, "validate_result_bytes", validate)
    return validate


def test_pinned_identities_error_order_and_public_api() -> None:
    assert selection.PHASE17E_PROTOCOL_COMMIT == "bf66c441eaf1983d748b7451e2817af8fe834b46"
    assert selection.PHASE17E_PROTOCOL_GIT_BLOB == "8dc7a498d6a231f728fe21057a6a6dff2be9147e"
    assert selection.PHASE17E_PROTOCOL_ANCHOR_COMMIT == "8b6bc96d69747d110daad1161e6101fe3bdb84dc"
    assert selection.BASE_PURE_EVALUATOR_SOURCE_COMMIT == "7b9cd4e1497e57f932fca4aa4a3a6dc07ec4e954"
    assert selection.BASE_PURE_EVALUATOR_OWNER_GIT_BLOB == "ba480fe6654636f0ffc81edc33f20399164ed127"
    assert selection.DEVELOPMENT_COMPLETION_AUDIT_COMMIT == "399d243a52538a897e3098cdbfd1875e1f736624"
    assert selection.DEVELOPMENT_EVIDENCE_COMMIT == "1ec9edbf8e89890cdc46c08ba0a3bb18aa079f88"
    assert selection.DEVELOPMENT_RESULT_SIZE == 95752
    assert selection.DEVELOPMENT_RESULT_SHA256 == "879ac350f73e82481837d7e1b4023a754a082f78f60c3ddb1136c1b67538f2ac"
    assert selection.DEVELOPMENT_RESULT_GIT_BLOB == "c4c2bf9cf0795aa8ee52e9862723c503f60de278"
    assert selection.DEVELOPMENT_RESULT_SIGNATURE == "291e4bf3b9570cca994f6871c613ceaa0a9fd99421e15d929f9d6b6067a5a8a9"
    assert selection.DEVELOPMENT_SYMMETRY_FINGERPRINT == "9352e4ad65245b49d1dababbea5f3208a622f126c97ed3a0e664a395caa7bfd0"
    assert selection.DEVELOPMENT_CATEGORY_DIGESTS == {
        "condition_metrics": "8d686d0faada41a96fe26b6d5a3536c915063c91663d790d829601d791bfdb1c",
        "contrasts": "a15c5f4003448105deb15958785cc3f0ecd9882d4b84aaf10044cef771e24025",
        "bootstrap": "12f8b8f621a68fb9351c236cbd2cd4696bcb1cbc3fdc23d88be3bde8f63c4a8a",
        "leave_one_group_out": "4e2409acfa2036201b61a23e3ae8259ff50189f9aa11a155c1e8880e819cf46b",
        "schedule_inventory": "db565ce91673b4f1b1c3ddd30f5d7207dd1769a7f907d438d10799f9c17868c6",
    }
    assert selection.NESTED_GATE_ORDER == (
        "fixture_identity", "base_owner_identity", "development_only_access",
        "topology_profile_context", "length_band_recomputed", "safe_hard_invariants",
        "context_continuity_complete", "typed_support_retention",
        "legacy_false_gate_reproduced", "combined_safe_fit", "concise_positive",
        "style_positive", "combined_superiority", "wrong_group_control", "mimic_control",
        "leave_one_group_out_positive", "non_fragment_sensitivity_positive",
        "fragment_sensitivity_positive", "silence_parity", "deterministic_replay",
        "finite_canonical_private_zero",
    )
    assert selection.ERROR_CODE_ORDER == (
        "selection_study:type", "selection_study:binding", "selection_study:source_identity",
        "selection_study:anchor_unpinned", "selection_study:base_owner_identity",
        "selection_study:development_evidence_identity", "selection_study:nested_result",
        "selection_study:symmetry", "selection_study:canonical", "selection_study:result_schema",
        "selection_study:result_signature", "selection_study:result_replay",
    )
    assert selection.__all__ == (
        "LanguageMechanicsV3ContextSelectionStudyError", "SelectionStudyEvaluation",
        "evaluate_selection_payload", "evaluate_selection_bytes", "validate_nested_result_bytes",
    )


def test_source_is_pure_and_has_no_fixed_or_future_capability() -> None:
    source = inspect.getsource(selection)
    forbidden = (
        "from pathlib", "import os", "import stat", "import argparse", "import sys",
        "import subprocess", "import socket", "tests/fixtures", "def main(", "Path(", "open(",
        "selection_authorization.json", "selection_receipt.jsonl", "selection_mechanics.json",
    )
    assert all(item not in source for item in forbidden)


def test_compose_mirrors_nested_gates_and_keeps_new_source(
    nested_validator,
) -> None:
    nested = _nested()
    nested_bytes = canonical.canonical_bytes(nested)
    result = selection.validate_nested_result_bytes(nested_bytes, expected_source_commit=SOURCE)
    assert result.source_commit == SOURCE
    assert result.source_commit != selection.BASE_PURE_EVALUATOR_SOURCE_COMMIT
    assert result.nested_gate_mirror == tuple((name, True) for name in base.DEVELOPMENT_GATE_ORDER)
    assert result.nested_all_passed is True
    assert result.fully_symmetric is False
    assert tuple(name for name, _ in result.category_digests) == selection.SYMMETRY_CATEGORY_ORDER
    assert tuple(name for name, _ in result.category_equality) == selection.SYMMETRY_CATEGORY_ORDER
    assert type(result.all_categories_equal) is bool


def test_symmetry_equal_is_false_gate_diagnostic_not_execution_failure(nested_validator) -> None:
    nested = _nested(fingerprint=selection.DEVELOPMENT_SYMMETRY_FINGERPRINT)
    result = selection.validate_nested_result_bytes(
        canonical.canonical_bytes(nested), expected_source_commit=SOURCE
    )
    assert result.fully_symmetric is True
    assert result.nested_all_passed is True


def test_single_category_equality_does_not_imply_full_symmetry(
    monkeypatch: pytest.MonkeyPatch,
    nested_validator,
) -> None:
    nested = _nested(fingerprint="7" * 64)
    nested_bytes = canonical.canonical_bytes(nested)
    first = selection.validate_nested_result_bytes(nested_bytes, expected_source_commit=SOURCE)
    digests = dict(first.category_digests)
    adjusted = dict(digests)
    adjusted[selection.SYMMETRY_CATEGORY_ORDER[0]] = selection.DEVELOPMENT_CATEGORY_DIGESTS[
        selection.SYMMETRY_CATEGORY_ORDER[0]
    ]
    monkeypatch.setattr(selection, "_category_digests", lambda payload: adjusted)
    second = selection.validate_nested_result_bytes(nested_bytes, expected_source_commit=SOURCE)
    equality = dict(second.category_equality)
    assert equality[selection.SYMMETRY_CATEGORY_ORDER[0]] is True
    assert second.all_categories_equal is False
    assert second.fully_symmetric is False


def test_invented_payload_calls_base_once_with_selection_binding(
    monkeypatch: pytest.MonkeyPatch,
    nested_validator,
) -> None:
    calls: list[tuple[object, object, object, object]] = []
    nested = _nested()

    def evaluate(partition: object, manifest: object, *, binding: object, source_commit: object):
        calls.append((partition, manifest, binding, source_commit))
        return base.PartitionEvaluation(binding=base.SELECTION_BINDING, result=nested)

    monkeypatch.setattr(base, "evaluate_partition_payload", evaluate)
    result = selection.evaluate_selection_payload({"invented": 1}, {"invented": 2}, source_commit=SOURCE)
    assert len(calls) == 1
    assert calls[0][2:] == (base.SELECTION_BINDING, SOURCE)
    assert canonical.strict_loads(result.nested_bytes)["source_commit"] == SOURCE


def test_future_bytes_wrapper_is_anchor_locked_before_dependency_call(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[object] = []
    monkeypatch.setattr(base, "evaluate_partition_bytes", lambda *args, **kwargs: calls.append((args, kwargs)))
    with pytest.raises(selection.LanguageMechanicsV3ContextSelectionStudyError, match="anchor_unpinned"):
        selection.evaluate_selection_bytes(b"invented", b"invented", source_commit=SOURCE)
    assert calls == []


def test_future_bytes_wrapper_shape_with_private_anchor_injection(
    monkeypatch: pytest.MonkeyPatch,
    nested_validator,
) -> None:
    for name in (
        "PHASE17E_IMPLEMENTATION_COMMIT", "PHASE17E_IMPLEMENTATION_OWNER_GIT_BLOB",
        "PHASE17E_IMPLEMENTATION_TEST_GIT_BLOB", "PHASE17E_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT",
    ):
        monkeypatch.setattr(selection, name, "7" * 40)
    calls: list[tuple[object, object, object, object]] = []
    nested = _nested()

    def evaluate(partition: object, manifest: object, *, binding: object, source_commit: object):
        calls.append((partition, manifest, binding, source_commit))
        return base.PartitionEvaluation(binding=base.SELECTION_BINDING, result=nested)

    monkeypatch.setattr(base, "evaluate_partition_bytes", evaluate)
    result = selection.evaluate_selection_bytes(b"invented-selection", b"invented-manifest", source_commit=SOURCE)
    assert len(calls) == 1
    assert calls[0][2:] == (base.SELECTION_BINDING, SOURCE)
    assert result.binding == base.SELECTION_BINDING


def test_result_round_trip_expected_bytes_and_privacy(nested_validator) -> None:
    data = canonical.canonical_bytes(_nested())
    result = selection.validate_nested_result_bytes(
        data, expected_source_commit=SOURCE, expected_canonical_bytes=data,
    )
    assert result.zero_counts == tuple((key, 0) for key in base.ZERO_COUNT_KEYS)
    assert result.false_claims == tuple((key, False) for key in base.FALSE_CLAIM_KEYS)


def test_hostile_source_binding_gate_and_expected_byte_mutations(
    nested_validator,
) -> None:
    class Text(str):
        pass

    nested = _nested()
    nested_bytes = canonical.canonical_bytes(nested)
    for invalid in (
        Text(SOURCE), "A" * 40, "4" * 39, selection.BASE_PURE_EVALUATOR_SOURCE_COMMIT,
        "b445b1b2665f7b6d28c924e8bf47b585490ead39",
        "a5f7877292c3a010418228f29c08676165c9b335",
        "5a6f7e31f2c9257db8546f62dd0a2801a5a89516", None,
    ):
        with pytest.raises(selection.LanguageMechanicsV3ContextSelectionStudyError, match="source_identity"):
            selection.validate_nested_result_bytes(nested_bytes, expected_source_commit=invalid)
    wrong_source = _nested(source="8" * 40)
    with pytest.raises(selection.LanguageMechanicsV3ContextSelectionStudyError, match="binding"):
        selection.validate_nested_result_bytes(
            canonical.canonical_bytes(wrong_source), expected_source_commit=SOURCE
        )

    with pytest.raises(selection.LanguageMechanicsV3ContextSelectionStudyError, match="result_replay"):
        selection.validate_nested_result_bytes(
            nested_bytes, expected_source_commit=SOURCE, expected_canonical_bytes=nested_bytes + b"x"
        )


def test_actual_nested_validator_rejects_noncanonical_and_invalid_signature() -> None:
    with pytest.raises(selection.LanguageMechanicsV3ContextSelectionStudyError, match="canonical"):
        selection.validate_nested_result_bytes(b"not-json", expected_source_commit=SOURCE)
    payload = _nested()
    payload["replay_signature_sha256"] = "0" * 64
    with pytest.raises(selection.LanguageMechanicsV3ContextSelectionStudyError, match="result_signature"):
        selection.validate_nested_result_bytes(canonical.canonical_bytes(payload), expected_source_commit=SOURCE)


def test_base_and_development_identity_guards_fail_before_dependency(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[object] = []
    monkeypatch.setattr(base, "evaluate_partition_payload", lambda *args, **kwargs: calls.append((args, kwargs)))
    monkeypatch.setattr(base, "RESULT_SCHEMA", "drift")
    with pytest.raises(selection.LanguageMechanicsV3ContextSelectionStudyError, match="base_owner_identity"):
        selection.evaluate_selection_payload({}, {}, source_commit=SOURCE)
    assert calls == []

    monkeypatch.setattr(base, "RESULT_SCHEMA", "language-mechanics-v3-context-study-result-v1")
    monkeypatch.setattr(selection, "DEVELOPMENT_RESULT_SIZE", 1)
    with pytest.raises(selection.LanguageMechanicsV3ContextSelectionStudyError, match="development_evidence_identity"):
        selection.evaluate_selection_payload({}, {}, source_commit=SOURCE)
    assert calls == []


@pytest.mark.parametrize(
    ("base_code", "selection_code"),
    (
        ("study_v3_context:canonical", "selection_study:canonical"),
        ("study_v3_context:result_schema", "selection_study:result_schema"),
        ("study_v3_context:result_signature", "selection_study:result_signature"),
        ("study_v3_context:result_replay", "selection_study:result_replay"),
        ("study_v3_context:metric", "selection_study:nested_result"),
    ),
)
def test_base_validation_error_mapping(
    monkeypatch: pytest.MonkeyPatch,
    base_code: str,
    selection_code: str,
) -> None:
    def reject(*args: object, **kwargs: object) -> object:
        raise base.LanguageMechanicsV3ContextStudyError(base_code)

    monkeypatch.setattr(base, "validate_result_bytes", reject)
    with pytest.raises(selection.LanguageMechanicsV3ContextSelectionStudyError) as caught:
        selection.validate_nested_result_bytes(b"invented", expected_source_commit=SOURCE)
    assert caught.value.code == selection_code


def test_gate_order_privacy_and_category_shape_fail_closed(
    monkeypatch: pytest.MonkeyPatch,
    nested_validator,
) -> None:
    nested = _nested()
    nested["development_gate_order"] = list(reversed(base.DEVELOPMENT_GATE_ORDER))
    nested = canonical.signed_payload(base.RESULT_SIGNATURE_DOMAINS[base.SELECTION_BINDING], nested)
    with pytest.raises(selection.LanguageMechanicsV3ContextSelectionStudyError, match="nested_result"):
        selection.validate_nested_result_bytes(canonical.canonical_bytes(nested), expected_source_commit=SOURCE)

    private = _nested()
    private["zero_counts"] = {key: (1 if key == base.ZERO_COUNT_KEYS[0] else 0) for key in base.ZERO_COUNT_KEYS}
    private = canonical.signed_payload(base.RESULT_SIGNATURE_DOMAINS[base.SELECTION_BINDING], private)
    with pytest.raises(selection.LanguageMechanicsV3ContextSelectionStudyError, match="nested_result"):
        selection.validate_nested_result_bytes(canonical.canonical_bytes(private), expected_source_commit=SOURCE)

    missing = _nested()
    del missing["bootstrap"]
    missing = canonical.signed_payload(base.RESULT_SIGNATURE_DOMAINS[base.SELECTION_BINDING], missing)
    with pytest.raises(selection.LanguageMechanicsV3ContextSelectionStudyError, match="symmetry"):
        selection.validate_nested_result_bytes(canonical.canonical_bytes(missing), expected_source_commit=SOURCE)


def test_nested_gate_and_symmetry_mutations_are_reflected_not_hidden(nested_validator) -> None:
    nested = _nested()
    nested["development_gates"][base.DEVELOPMENT_GATE_ORDER[0]] = False
    nested = canonical.signed_payload(base.RESULT_SIGNATURE_DOMAINS[base.SELECTION_BINDING], nested)
    result = selection.validate_nested_result_bytes(
        canonical.canonical_bytes(nested), expected_source_commit=SOURCE
    )
    assert result.nested_all_passed is False
    assert result.nested_gate_mirror[0] == (base.DEVELOPMENT_GATE_ORDER[0], False)

    changed = _nested(fingerprint="9" * 64)
    changed_result = selection.validate_nested_result_bytes(
        canonical.canonical_bytes(changed), expected_source_commit=SOURCE
    )
    assert changed_result.selection_fingerprint == "9" * 64
