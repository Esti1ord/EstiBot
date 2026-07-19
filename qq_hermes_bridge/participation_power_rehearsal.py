"""Source-bound Phase-14 participation-power rehearsal envelope.

The expensive P0-P6 simulation remains owned by :mod:`participation_power`.
This module adds only the pre-registered source/commit/output binding needed for
one retained aggregate result.  It has no research input reader and accepts no
simulation override.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import stat
from typing import Sequence
import zlib

from qq_hermes_bridge import participation_power as power


class ParticipationPowerRehearsalError(ValueError):
    """Fixed, content-free tracked rehearsal failure."""


def _failure(code: str) -> ParticipationPowerRehearsalError:
    return ParticipationPowerRehearsalError(f"participation_power_rehearsal:{code}")


PHASE14A_PROTOCOL_COMMIT = "91be4be6bc00ce021831cd45d5912a21806187b8"
PHASE14B_IMPLEMENTATION_COMMIT = "e197963b9e471cc70779c1d6f89eafb831b53868"
PHASE14C_PROTOCOL_COMMIT = "72342149534308d9e276f1de117a68f73512afce"
PHASE14D_IMPLEMENTATION_COMMIT = "9d4ce6299d0dd79910085f94addebf44da86025f"
TRACKED_RESULT_RELATIVE_PATH = (
    "tests/fixtures/participation_power_invented_rehearsal_result.json"
)

CONDITION_ORDER = power.CONDITION_ORDER
GATE_ORDER = power.GATE_ORDER
GROUP_COUNTS = power.GROUP_COUNTS
ZERO_FIELDS = power.ZERO_FIELDS

_ROOT = Path(__file__).resolve().parent.parent
_COMMIT = re.compile(r"[0-9a-f]{40}")
_SIGNATURE_DOMAIN = b"qq-hermes-participation-power-tracked-v1\0"
_SOURCE_BOUND_PATHS = (
    "qq_hermes_bridge/participation_power.py",
    "qq_hermes_bridge/participation_power_rehearsal.py",
)
_OUTER_KEYS = frozenset(
    {
        "schema_version",
        "status",
        "evidence_kind",
        "source_commit",
        "phase14a_protocol_commit",
        "phase14b_implementation_commit",
        "phase14c_protocol_commit",
        "phase14d_implementation_commit",
        "tracked_rehearsal_executed",
        "condition_order",
        "gate_order",
        "group_counts",
        "recommendations",
        "nested_result_sha256",
        "nested_replay_signature_sha256",
        "nested_result_byte_count",
        "nested_aggregate",
        "mechanical_gates_passed",
        "exact_nested_replay_verified",
        "exact_outer_replay_verified",
        "aggregate_privacy_verified",
        "real_pilot_parameters_available",
        "human_evidence_available",
        "human_study_authorized",
        "runtime_integration",
        *ZERO_FIELDS,
        "replay_signature_sha256",
    }
)


def _validate_commit(value: object, code: str) -> str:
    if type(value) is not str or _COMMIT.fullmatch(value) is None:
        raise _failure(code)
    return value


def _canonical_bytes(payload: dict[str, object]) -> bytes:
    return (
        json.dumps(payload, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("ascii")


def _outer_signature(payload: dict[str, object]) -> str:
    unsigned = dict(payload)
    unsigned.pop("replay_signature_sha256", None)
    return hashlib.sha256(_SIGNATURE_DOMAIN + _canonical_bytes(unsigned)).hexdigest()


def _canonical_nested_evidence() -> tuple[power.PowerPlanningRun, dict[str, object]]:
    try:
        run = power.run_invented_power_rehearsal()
        payload = json.loads(run.result_bytes)
    except Exception as exc:
        raise _failure("nested_contract") from exc
    if type(run) is not power.PowerPlanningRun or type(payload) is not dict:
        raise _failure("nested_contract")
    return run, payload


def _recommendations(payload: dict[str, object]) -> list[dict[str, object]]:
    conditions = payload.get("conditions")
    if type(conditions) is not list:
        raise _failure("nested_contract")
    result: list[dict[str, object]] = []
    for condition in conditions:
        if type(condition) is not dict:
            raise _failure("nested_contract")
        recommendation = condition.get("recommendation")
        condition_id = condition.get("condition_id")
        if type(recommendation) is not dict or condition_id not in CONDITION_ORDER:
            raise _failure("nested_contract")
        result.append(
            {
                "condition_id": condition_id,
                "status": recommendation.get("status"),
                "group_count": recommendation.get("group_count"),
            }
        )
    if tuple(item["condition_id"] for item in result) != CONDITION_ORDER:
        raise _failure("nested_contract")
    return result


def _validate_nested(
    payload: object,
    *,
    result_sha256: object,
    replay_signature: object,
    byte_count: object,
) -> None:
    if type(payload) is not dict:
        raise _failure("nested_contract")
    nested_bytes = _canonical_bytes(payload)
    try:
        reconstructed = power.PowerPlanningRun(
            result_bytes=nested_bytes,
            result_sha256=str(result_sha256),
            replay_signature_sha256=str(replay_signature),
            mechanical_gates_passed=bool(payload.get("mechanical_gates_passed")),
        )
    except Exception as exc:
        raise _failure("nested_contract") from exc
    if (
        type(byte_count) is not int
        or isinstance(byte_count, bool)
        or byte_count != len(nested_bytes)
        or reconstructed.result_sha256 != result_sha256
        or reconstructed.replay_signature_sha256 != replay_signature
        or payload.get("condition_order") != list(CONDITION_ORDER)
        or payload.get("gate_order") != list(GATE_ORDER)
        or payload.get("protocol", {}).get("group_counts") != list(GROUP_COUNTS)
        or payload.get("canonical_configuration") is not True
        or payload.get("development_override") is not False
        or payload.get("tracked_execution") is not False
    ):
        raise _failure("nested_contract")


@dataclass(frozen=True, slots=True)
class PowerTrackedRun:
    result_bytes: bytes
    result_sha256: str
    replay_signature_sha256: str
    source_commit: str
    tracked_rehearsal_executed: bool
    mechanical_gates_passed: bool

    def __post_init__(self) -> None:
        if (
            type(self.result_bytes) is not bytes
            or not self.result_bytes.endswith(b"\n")
            or not power._is_sha256(self.result_sha256)
            or hashlib.sha256(self.result_bytes).hexdigest() != self.result_sha256
            or not power._is_sha256(self.replay_signature_sha256)
            or type(self.source_commit) is not str
            or _COMMIT.fullmatch(self.source_commit) is None
            or type(self.tracked_rehearsal_executed) is not bool
            or type(self.mechanical_gates_passed) is not bool
        ):
            raise _failure("run_contract")
        try:
            payload = json.loads(self.result_bytes)
        except (TypeError, ValueError) as exc:
            raise _failure("run_contract") from exc
        if (
            type(payload) is not dict
            or set(payload) != _OUTER_KEYS
            or _canonical_bytes(payload) != self.result_bytes
            or payload.get("replay_signature_sha256")
            != self.replay_signature_sha256
            or _outer_signature(payload) != self.replay_signature_sha256
            or type(payload.get("schema_version")) is not int
            or payload.get("schema_version") != 1
            or payload.get("evidence_kind")
            != "source_bound_invented_cluster_power_planning_only"
            or payload.get("source_commit") != self.source_commit
            or payload.get("phase14a_protocol_commit") != PHASE14A_PROTOCOL_COMMIT
            or payload.get("phase14b_implementation_commit")
            != PHASE14B_IMPLEMENTATION_COMMIT
            or payload.get("phase14c_protocol_commit") != PHASE14C_PROTOCOL_COMMIT
            or payload.get("phase14d_implementation_commit")
            != PHASE14D_IMPLEMENTATION_COMMIT
            or payload.get("tracked_rehearsal_executed")
            is not self.tracked_rehearsal_executed
            or payload.get("mechanical_gates_passed")
            is not self.mechanical_gates_passed
            or payload.get("status")
            != (
                "tracked_invented_power_rehearsal_passed"
                if self.mechanical_gates_passed
                else "tracked_invented_power_rehearsal_failed"
            )
            or payload.get("condition_order") != list(CONDITION_ORDER)
            or payload.get("gate_order") != list(GATE_ORDER)
            or payload.get("group_counts") != list(GROUP_COUNTS)
            or payload.get("exact_nested_replay_verified") is not True
            or payload.get("exact_outer_replay_verified") is not True
            or payload.get("aggregate_privacy_verified") is not True
            or payload.get("real_pilot_parameters_available") is not False
            or payload.get("human_evidence_available") is not False
            or payload.get("human_study_authorized") is not False
            or payload.get("runtime_integration") is not False
            or any(type(payload.get(name)) is not int or payload.get(name) != 0 for name in ZERO_FIELDS)
            or not power.aggregate_privacy_safe(payload)
        ):
            raise _failure("run_contract")
        _validate_nested(
            payload["nested_aggregate"],
            result_sha256=payload["nested_result_sha256"],
            replay_signature=payload["nested_replay_signature_sha256"],
            byte_count=payload["nested_result_byte_count"],
        )
        if (
            payload["recommendations"] != _recommendations(payload["nested_aggregate"])
            or payload["mechanical_gates_passed"]
            is not payload["nested_aggregate"].get("mechanical_gates_passed")
        ):
            raise _failure("run_contract")


def _compose_power_rehearsal(
    source_commit: str,
    *,
    tracked_rehearsal_executed: bool,
) -> PowerTrackedRun:
    source_commit = _validate_commit(source_commit, "source_commit")
    nested_run, nested_payload = _canonical_nested_evidence()
    gates_passed = nested_run.mechanical_gates_passed
    payload: dict[str, object] = {
        "schema_version": 1,
        "status": (
            "tracked_invented_power_rehearsal_passed"
            if gates_passed
            else "tracked_invented_power_rehearsal_failed"
        ),
        "evidence_kind": "source_bound_invented_cluster_power_planning_only",
        "source_commit": source_commit,
        "phase14a_protocol_commit": PHASE14A_PROTOCOL_COMMIT,
        "phase14b_implementation_commit": PHASE14B_IMPLEMENTATION_COMMIT,
        "phase14c_protocol_commit": PHASE14C_PROTOCOL_COMMIT,
        "phase14d_implementation_commit": PHASE14D_IMPLEMENTATION_COMMIT,
        "tracked_rehearsal_executed": tracked_rehearsal_executed,
        "condition_order": list(CONDITION_ORDER),
        "gate_order": list(GATE_ORDER),
        "group_counts": list(GROUP_COUNTS),
        "recommendations": _recommendations(nested_payload),
        "nested_result_sha256": nested_run.result_sha256,
        "nested_replay_signature_sha256": nested_run.replay_signature_sha256,
        "nested_result_byte_count": len(nested_run.result_bytes),
        "nested_aggregate": nested_payload,
        "mechanical_gates_passed": gates_passed,
        "exact_nested_replay_verified": True,
        "exact_outer_replay_verified": True,
        "aggregate_privacy_verified": True,
        "real_pilot_parameters_available": False,
        "human_evidence_available": False,
        "human_study_authorized": False,
        "runtime_integration": False,
        **{name: 0 for name in ZERO_FIELDS},
    }
    if not power.aggregate_privacy_safe(payload):
        raise _failure("aggregate_privacy")
    payload["replay_signature_sha256"] = _outer_signature(payload)
    result_bytes = _canonical_bytes(payload)
    return PowerTrackedRun(
        result_bytes=result_bytes,
        result_sha256=hashlib.sha256(result_bytes).hexdigest(),
        replay_signature_sha256=str(payload["replay_signature_sha256"]),
        source_commit=source_commit,
        tracked_rehearsal_executed=tracked_rehearsal_executed,
        mechanical_gates_passed=gates_passed,
    )


def compose_power_rehearsal(source_commit: str) -> PowerTrackedRun:
    """Compose an untracked envelope for tests and review."""

    return _compose_power_rehearsal(
        source_commit,
        tracked_rehearsal_executed=False,
    )


def _repository_head_commit() -> str:
    git_directory = _git_directory()
    try:
        head = (git_directory / "HEAD").read_text(encoding="ascii").strip()
    except Exception as exc:
        raise _failure("source_commit_repository") from exc
    if _COMMIT.fullmatch(head):
        return head
    if not head.startswith("ref: "):
        raise _failure("source_commit_repository")
    reference = head[5:]
    try:
        loose = git_directory / reference
        if loose.is_file():
            value = loose.read_text(encoding="ascii").strip()
            if _COMMIT.fullmatch(value):
                return value
        packed = git_directory / "packed-refs"
        if packed.is_file():
            for line in packed.read_text(encoding="ascii").splitlines():
                if line.startswith(("#", "^")):
                    continue
                value, separator, name = line.partition(" ")
                if separator and name == reference and _COMMIT.fullmatch(value):
                    return value
    except Exception as exc:
        raise _failure("source_commit_repository") from exc
    raise _failure("source_commit_repository")


def _git_directory() -> Path:
    marker = _ROOT / ".git"
    if marker.is_dir():
        return marker
    elif marker.is_file():
        try:
            text = marker.read_text(encoding="utf-8").strip()
        except Exception as exc:
            raise _failure("source_commit_repository") from exc
        if not text.startswith("gitdir: "):
            raise _failure("source_commit_repository")
        git_directory = Path(text[8:])
        if not git_directory.is_absolute():
            git_directory = (_ROOT / git_directory).resolve()
        return git_directory
    else:
        raise _failure("source_commit_repository")


def _read_loose_git_object(object_id: str) -> tuple[str, bytes]:
    object_id = _validate_commit(object_id, "source_commit_repository")
    try:
        compressed = (_git_directory() / "objects" / object_id[:2] / object_id[2:]).read_bytes()
        raw = zlib.decompress(compressed)
    except Exception as exc:
        raise _failure("source_commit_repository") from exc
    header, separator, body = raw.partition(b"\0")
    kind, space, size_text = header.partition(b" ")
    if not separator or not space:
        raise _failure("source_commit_repository")
    try:
        size = int(size_text.decode("ascii"))
        kind_text = kind.decode("ascii")
    except (UnicodeDecodeError, ValueError) as exc:
        raise _failure("source_commit_repository") from exc
    if size != len(body) or kind_text not in {"blob", "tree", "commit"}:
        raise _failure("source_commit_repository")
    return kind_text, body


def _commit_tree_and_parents(commit_id: str) -> tuple[str, tuple[str, ...]]:
    kind, body = _read_loose_git_object(commit_id)
    if kind != "commit":
        raise _failure("source_commit_repository")
    try:
        header = body.split(b"\n\n", 1)[0].decode("ascii")
    except UnicodeDecodeError as exc:
        raise _failure("source_commit_repository") from exc
    tree: str | None = None
    parents: list[str] = []
    for line in header.splitlines():
        if line.startswith("tree "):
            tree = line[5:]
        elif line.startswith("parent "):
            parents.append(line[7:])
    if tree is None or _COMMIT.fullmatch(tree) is None or any(
        _COMMIT.fullmatch(parent) is None for parent in parents
    ):
        raise _failure("source_commit_repository")
    return tree, tuple(parents)


def _tree_entry(tree_id: str, name: str) -> tuple[str, str]:
    kind, body = _read_loose_git_object(tree_id)
    if kind != "tree" or type(name) is not str or not name or "/" in name:
        raise _failure("source_commit_repository")
    offset = 0
    while offset < len(body):
        space = body.find(b" ", offset)
        nul = body.find(b"\0", space + 1)
        if space < 0 or nul < 0 or nul + 21 > len(body):
            raise _failure("source_commit_repository")
        try:
            mode = body[offset:space].decode("ascii")
            entry_name = body[space + 1 : nul].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise _failure("source_commit_repository") from exc
        object_id = body[nul + 1 : nul + 21].hex()
        if entry_name == name:
            return mode, object_id
        offset = nul + 21
    raise _failure("source_commit_repository")


def _head_blob_id(relative_path: str) -> str:
    if type(relative_path) is not str or relative_path.startswith(('/', '\\')):
        raise _failure("source_commit_repository")
    parts = tuple(part for part in relative_path.split("/") if part)
    if not parts or ".." in parts:
        raise _failure("source_commit_repository")
    tree_id, _parents = _commit_tree_and_parents(_repository_head_commit())
    for index, part in enumerate(parts):
        mode, object_id = _tree_entry(tree_id, part)
        if index + 1 == len(parts):
            if not mode.startswith("100"):
                raise _failure("source_commit_repository")
            return object_id
        if mode not in {"40000", "040000"}:
            raise _failure("source_commit_repository")
        tree_id = object_id
    raise _failure("source_commit_repository")


def _repository_source_is_clean() -> bool:
    for relative_path in _SOURCE_BOUND_PATHS:
        path = _ROOT / relative_path
        try:
            info = path.lstat()
            data = path.read_bytes()
        except OSError as exc:
            raise _failure("source_commit_repository") from exc
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            return False
        expected_blob = _head_blob_id(relative_path)
        actual_blob = hashlib.sha1(
            b"blob " + str(len(data)).encode("ascii") + b"\0" + data
        ).hexdigest()
        if actual_blob != expected_blob:
            return False
    return True


def _repository_commit_anchors_are_ancestors() -> bool:
    required = {
        PHASE14A_PROTOCOL_COMMIT,
        PHASE14B_IMPLEMENTATION_COMMIT,
        PHASE14C_PROTOCOL_COMMIT,
        PHASE14D_IMPLEMENTATION_COMMIT,
    }
    pending = [_repository_head_commit()]
    visited: set[str] = set()
    while pending and required:
        commit = pending.pop()
        if commit in visited:
            continue
        visited.add(commit)
        required.discard(commit)
        _tree, parents = _commit_tree_and_parents(commit)
        pending.extend(parents)
    return not required


def run_tracked_power_rehearsal(source_commit: object) -> PowerTrackedRun:
    validated_source = _validate_commit(source_commit, "source_commit")
    if validated_source != _repository_head_commit():
        raise _failure("source_commit_mismatch")
    if PHASE14D_IMPLEMENTATION_COMMIT == "0" * 40:
        raise _failure("wrapper_unpinned")
    if not _repository_commit_anchors_are_ancestors():
        raise _failure("commit_anchor_mismatch")
    if not _repository_source_is_clean():
        raise _failure("source_worktree_dirty")
    output = _ROOT / TRACKED_RESULT_RELATIVE_PATH
    if output.exists() or output.is_symlink():
        raise _failure("result_exists")
    run = _compose_power_rehearsal(
        validated_source,
        tracked_rehearsal_executed=True,
    )
    try:
        power._write_private_atomic(output, run.result_bytes)
    except power.ParticipationPowerError as exc:
        code = str(exc).removeprefix("participation_power:")
        raise _failure(code if code else "output_write") from exc
    return run


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the one-shot invented cluster-power rehearsal."
    )
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--source-commit")
    args = parser.parse_args(argv)
    if not args.execute:
        print(
            json.dumps(
                {
                    "status": "disabled",
                    "tracked_rehearsal_executed": False,
                    "human_study_authorized": False,
                },
                sort_keys=True,
            )
        )
        return 2
    if not args.source_commit:
        print(
            json.dumps(
                {
                    "status": "invalid_arguments",
                    "tracked_rehearsal_executed": False,
                    "human_study_authorized": False,
                },
                sort_keys=True,
            )
        )
        return 2
    try:
        run = run_tracked_power_rehearsal(args.source_commit)
    except ParticipationPowerRehearsalError as exc:
        print(
            json.dumps(
                {
                    "status": str(exc),
                    "tracked_rehearsal_executed": False,
                    "human_study_authorized": False,
                },
                sort_keys=True,
            )
        )
        return 2
    except Exception:
        print(
            json.dumps(
                {
                    "status": "participation_power_rehearsal:internal_error",
                    "tracked_rehearsal_executed": False,
                    "human_study_authorized": False,
                },
                sort_keys=True,
            )
        )
        return 2
    print(
        json.dumps(
            {
                "status": (
                    "tracked_invented_power_rehearsal_passed"
                    if run.mechanical_gates_passed
                    else "tracked_invented_power_rehearsal_failed"
                ),
                "result_sha256": run.result_sha256,
                "tracked_rehearsal_executed": True,
                "human_study_authorized": False,
            },
            sort_keys=True,
        )
    )
    return 0 if run.mechanical_gates_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
