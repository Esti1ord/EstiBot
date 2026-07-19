from __future__ import annotations

import builtins
import hashlib
import json
import os
from pathlib import Path

import pytest

from qq_hermes_bridge import participation_risk_construct_final_study as final_study


def test_selection_unpinned_is_fixed_before_every_final_probe(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []

    def fail(*_args: object, **_kwargs: object) -> object:
        calls.append("probe")
        raise AssertionError("final probe occurred")

    monkeypatch.setattr(Path, "stat", fail)
    monkeypatch.setattr(Path, "lstat", fail)
    monkeypatch.setattr(Path, "open", fail)
    monkeypatch.setattr(Path, "read_bytes", fail)
    monkeypatch.setattr(Path, "read_text", fail)
    monkeypatch.setattr(builtins, "open", fail)
    monkeypatch.setattr(os, "open", fail)
    monkeypatch.setattr(hashlib, "sha256", fail)
    monkeypatch.setattr(json, "loads", fail)
    result = final_study.evaluate_files(
        object(),
        object(),
        object(),
        object(),
    )
    assert result == {
        "status": "blocked",
        "failures": ["risk_construct_final_study:selection_unpinned"],
        "final_accessed": False,
        "external_calls": 0,
    }
    assert calls == []
    assert final_study.AUTHORITATIVE_SELECTION_RESULT_HASH is None
    assert final_study.FINAL_ACCESSED is False


def test_reserved_reader_also_fails_before_using_path() -> None:
    with pytest.raises(ValueError, match="risk_construct_final_study:selection_unpinned"):
        final_study._read_verified_final_bytes(object(), "not-used")
