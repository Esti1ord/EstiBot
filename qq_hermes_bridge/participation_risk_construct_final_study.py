"""Inert Phase-11 final gate; selection evidence is not pinned yet."""
from __future__ import annotations


AUTHORITATIVE_SELECTION_RESULT_HASH: str | None = None
FINAL_ACCESSED = False


def evaluate_files(
    final_path: object,
    manifest_path: object,
    protocol_path: object,
    selection_result_path: object,
) -> dict[str, object]:
    """Fail before probing any supplied path until selection is pinned."""
    del final_path, manifest_path, protocol_path, selection_result_path
    if AUTHORITATIVE_SELECTION_RESULT_HASH is None:
        return {
            "status": "blocked",
            "failures": ["risk_construct_final_study:selection_unpinned"],
            "final_accessed": False,
            "external_calls": 0,
        }
    raise RuntimeError("Phase-11 final success path is unavailable before the selection-evidence commit")


def _read_verified_final_bytes(path: object, expected_sha256: str) -> bytes:
    """Reserved for a separately approved post-selection final phase."""
    del path, expected_sha256
    if AUTHORITATIVE_SELECTION_RESULT_HASH is None:
        raise ValueError("risk_construct_final_study:selection_unpinned")
    raise RuntimeError("Phase-11 final implementation is not active")
