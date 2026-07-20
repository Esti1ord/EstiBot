from __future__ import annotations

import inspect

import pytest

from qq_hermes_bridge import language_mechanics_v3_context_study as study


def test_public_api_is_pure_and_filesystem_entry_is_absent() -> None:
    assert study.__all__ == (
        "LanguageMechanicsV3ContextStudyError",
        "ContextCandidateScore",
        "PartitionEvaluation",
        "evaluate_partition_payload",
        "evaluate_partition_bytes",
        "render_result_bytes",
        "validate_result_bytes",
    )
    for name in (
        "FIXED_DEVELOPMENT_RESULT_PATH",
        "load_development_bytes",
        "evaluate_development_files",
        "main",
        "_implementation_ready",
    ):
        assert not hasattr(study, name)


def test_capability_correction_and_spent_source_are_pinned() -> None:
    assert study.PHASE17D_CAPABILITY_CORRECTION_COMMIT == "778c6dac368d1972f2a37da3b990a37b89eb3224"
    assert study.PHASE17D_CAPABILITY_CORRECTION_ANCHOR_COMMIT == "adc7deac89218e98ff1c472cffaf670c333ed79a"
    assert study.PHASE17D_UNAUTHORIZED_FIXED_READ_FAILURE_COMMIT == "14eddbd1f7ea4458b099016adbca99eeb3955acf"
    assert study.PHASE17D_SPENT_EVALUATOR_SOURCE_COMMIT == "b445b1b2665f7b6d28c924e8bf47b585490ead39"
    identities = study._protocol_identities()
    assert identities["phase17d_unauthorized_fixed_read_failure_commit"] == study.PHASE17D_UNAUTHORIZED_FIXED_READ_FAILURE_COMMIT
    assert identities["phase17d_spent_evaluator_source_commit"] == study.PHASE17D_SPENT_EVALUATOR_SOURCE_COMMIT
    assert identities["phase17d_pure_evaluator_implementation_commit"] == "0" * 40


def test_source_contains_no_filesystem_cli_or_future_locator() -> None:
    source = inspect.getsource(study)
    forbidden = (
        "import argparse",
        "from pathlib import Path",
        "import os",
        "import stat",
        "import sys",
        "tests/fixtures",
        "load_development_bytes",
        "evaluate_development_files",
        "def main(",
        "if __name__ ==",
        "language_mechanics_v3_selection.json",
        "language_mechanics_v3_final.json",
    )
    assert all(item not in source for item in forbidden)


def test_bytes_boundary_rejects_nonbytes_without_filesystem(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[object] = []

    def forbidden(*args: object, **kwargs: object) -> object:
        calls.append((args, kwargs))
        raise AssertionError("filesystem capability must not exist")

    monkeypatch.setattr(study.base, "load_development_bytes", forbidden)
    with pytest.raises(study.LanguageMechanicsV3ContextStudyError, match="type"):
        study.evaluate_partition_bytes(
            "not-bytes",
            b"{}\n",
            binding=study.DEVELOPMENT_BINDING,
            source_commit="5" * 40,
        )
    assert calls == []


def test_source_label_remains_exact_but_is_not_authorization() -> None:
    class Text(str):
        pass

    assert study._source_commit("6" * 40) == "6" * 40
    for invalid in (Text("6" * 40), "A" * 40, "6" * 39, None):
        with pytest.raises(study.LanguageMechanicsV3ContextStudyError, match="source_identity"):
            study._source_commit(invalid)
