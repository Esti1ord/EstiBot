"""Phase-10C gate skeleton; tracked final success is disabled in Phase-10B."""
from __future__ import annotations

import os
from pathlib import Path


AUTHORITATIVE_PARAMETER_HASH: str | None = None
FINAL_ACCESSED = False


def evaluate_files(
    final_path: str | os.PathLike[str],
    manifest_path: str | os.PathLike[str],
    amendment_path: str | os.PathLike[str],
    parameter_path: str | os.PathLike[str],
) -> dict[str, object]:
    del final_path, manifest_path, amendment_path, parameter_path
    if AUTHORITATIVE_PARAMETER_HASH is None:
        return {
            "status": "blocked",
            "failures": ["probability_final_study:parameter_unpinned"],
            "final_accessed": False,
            "external_calls": 0,
        }
    raise RuntimeError("Phase-10C tracked success path is unavailable before the parameter-evidence commit")


def _read_verified_final_bytes(path: Path, expected_sha256: str) -> bytes:
    """Reserved for Phase-10C after AUTHORITATIVE_PARAMETER_HASH is pinned."""
    if AUTHORITATIVE_PARAMETER_HASH is None:
        raise ValueError("probability_final_study:parameter_unpinned")
    raise RuntimeError("Phase-10C implementation is not active")
