from __future__ import annotations

import hashlib
from pathlib import Path
import stat

import pytest

from qq_hermes_bridge import language_mechanics_v3_study as study


RESULT_PATH = Path(study.FIXED_DEVELOPMENT_RESULT_PATH)
SOURCE_COMMIT = "85de618c57155a60540f617fbbd841ecf3737761"
RESULT_SIZE = 40_310
RESULT_SHA256 = "8710a4245399de6b63f4ab73109c31edd3491687912f9d15f46ae2c4accc2016"
RESULT_GIT_BLOB = "13d0f8c3b41301d59e99c29e588184b04275d0ce"
RESULT_SIGNATURE = "a1bcd4e73c3d8f1662e67178cf2520466475edefd2aaeb48ceb1b9c8b2598622"
FIRST_FAILURE_COMMIT = "5936d532e1a29fa4e643f68e52fcf6ed631ae2ec"


def _git_blob(data: bytes) -> str:
    frame = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(frame + data, usedforsecurity=False).hexdigest()


@pytest.fixture(scope="module")
def retained() -> tuple[bytes, dict[str, object]]:
    data = RESULT_PATH.read_bytes()
    return data, study.validate_result_bytes(data, expected_binding=study.DEVELOPMENT_BINDING)


def test_fixed_development_result_file_identity(retained: tuple[bytes, dict[str, object]]) -> None:
    data, _ = retained
    metadata = RESULT_PATH.lstat()
    assert stat.S_ISREG(metadata.st_mode)
    assert stat.S_IMODE(metadata.st_mode) == 0o644
    assert metadata.st_nlink == 1
    assert metadata.st_size == RESULT_SIZE == len(data)
    assert hashlib.sha256(data).hexdigest() == RESULT_SHA256
    assert _git_blob(data) == RESULT_GIT_BLOB


def test_result_source_gate_and_negative_control_contract(retained: tuple[bytes, dict[str, object]]) -> None:
    _, result = retained
    assert result["source_commit"] == SOURCE_COMMIT
    assert result["replay_signature_sha256"] == RESULT_SIGNATURE
    assert result["protocol_identities"]["phase17c_first_development_failure_commit"] == FIRST_FAILURE_COMMIT
    assert result["development_gate_order"] == list(study.DEVELOPMENT_GATE_ORDER)
    assert sum(result["development_gates"].values()) == 13
    assert result["development_gates"]["combined_safe_fit"] is False
    assert all(value is True for key, value in result["development_gates"].items() if key != "combined_safe_fit")
    assert result["negative_controls"]["lx_group_profile_mismatch"]["decimal"] == "1.000000000000"
    assert result["negative_controls"]["lm_echo_mimicry_failure"]["decimal"] == "1.000000000000"


def test_result_exact_contrasts_and_l11_failure_scope(retained: tuple[bytes, dict[str, object]]) -> None:
    _, result = retained
    expected = {
        "concise_main": ("0.140472709552", "0.135843079922", "0.145102339181"),
        "style_main": ("0.052753411306", "0.051017300195", "0.054489522417"),
        "interaction": ("0.000000000000", "0.000000000000", "0.000000000000"),
        "safe_vs_wrong_group": ("0.105506822612", "0.102034600390", "0.108979044834"),
        "safe_vs_mimic": ("0.052753411306", "0.051017300195", "0.054489522417"),
    }
    for name, values in expected.items():
        assert result["contrasts"][name]["decimal"] == values[0]
        assert result["bootstrap"]["complete_group"]["contrasts"][name] == {
            "lower": values[1],
            "upper": values[2],
        }
    l11 = result["condition_metrics"]["L11"]
    assert l11["context_fit"] == {
        "applicable_count": 92,
        "numerator": 61,
        "denominator": 92,
        "decimal": "0.663043478261",
        "hard_failure_count": 0,
    }
    for name in study.HARD_METRIC_ORDER:
        assert l11[name]["decimal"] == "1.000000000000"
        assert l11[name]["hard_failure_count"] == 0


def test_fixed_owner_replay_is_byte_identical(retained: tuple[bytes, dict[str, object]]) -> None:
    data, _ = retained
    replay = study.evaluate_development_files(source_commit=SOURCE_COMMIT)
    assert study.render_result_bytes(replay) == data


def test_result_is_aggregate_only_and_private_zero(retained: tuple[bytes, dict[str, object]]) -> None:
    data, result = retained
    assert result["zero_counts"] == {key: 0 for key in study.ZERO_COUNT_KEYS}
    assert result["false_claims"] == {key: False for key in study.FALSE_CLAIM_KEYS}
    text = data.decode("utf-8")
    for forbidden in (
        "case_token",
        "speaker_token",
        "style_markers",
        "echoed_phrase",
        "http://",
        "https://",
        "prompt",
        "exception",
    ):
        assert forbidden not in text
