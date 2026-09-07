"""Read-only fixed cohort gate for repaired native-score OCR diagnostics."""
from __future__ import annotations

import json
import sys
from typing import Any

from . import ocr_local_empty_gate as legacy
from .ocr_local_empty_shadow import NATIVE_COHORT_STAT


SCHEMA = "ocr-local-empty-native-cohort-v1"
REPAIR_COMMIT = "f060077af52e2a9cce1c39e018f8392781cd0390"


def evaluate_lines(lines: object) -> dict[str, Any]:
    result = {
        "schema": SCHEMA,
        "source_stat": NATIVE_COHORT_STAT,
        "repair_commit": REPAIR_COMMIT,
        "legacy_evidence_reused": False,
        "gate": legacy._evaluate_target_lines(lines, target_stat=NATIVE_COHORT_STAT),
    }
    return validate_result(result)


def evaluate_file(path: object) -> dict[str, Any]:
    if type(path) is not str or not path:
        raise legacy.OCRLocalEmptyGateError("empty_gate_error:type")
    return evaluate_lines(legacy._read_snapshot_lines(path))


def validate_result(value: object) -> dict[str, Any]:
    if (
        type(value) is not dict
        or set(value) != {
            "schema", "source_stat", "repair_commit", "legacy_evidence_reused", "gate",
        }
        or type(value.get("schema")) is not str
        or value["schema"] != SCHEMA
        or type(value.get("source_stat")) is not str
        or value["source_stat"] != NATIVE_COHORT_STAT
        or type(value.get("repair_commit")) is not str
        or value["repair_commit"] != REPAIR_COMMIT
        or value.get("legacy_evidence_reused") is not False
    ):
        raise legacy.OCRLocalEmptyGateError("empty_gate_error:evaluation")
    legacy.validate_result(value["gate"])
    return value


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    try:
        if len(arguments) != 1 or type(arguments[0]) is not str:
            raise legacy.OCRLocalEmptyGateError("empty_gate_error:type")
        result = evaluate_file(arguments[0])
    except legacy.OCRLocalEmptyGateError as exc:
        print(json.dumps({"schema": SCHEMA, "error": exc.code}, sort_keys=True))
        return 2
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0 if result["gate"]["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
