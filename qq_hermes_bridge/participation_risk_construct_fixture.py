"""Deterministic schema-v6 participation-risk construct benchmark freeze.

This owner is standard-library-only and authoring-only.  It freezes invented
primitive snapshots and their matched-pair metadata; it does not implement or
invoke a risk measurement, participation decision, model, or final evaluator.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import copy
import hashlib
import json
import math
from pathlib import Path


SCHEMA_VERSION = 6
CASE_COUNT = 864
GROUP_COUNT = 36
SESSION_COUNT = 108
CASES_PER_GROUP = 24
CASES_PER_SESSION = 8
PARTITIONS = (
    ("development", 288, 12),
    ("calibration", 144, 6),
    ("selection", 144, 6),
    ("final", 288, 12),
)
CHANNELS = (
    "floor_ownership",
    "explicit_rejection",
    "agent_saturation",
    "speaker_monopoly",
    "sensitivity_conflict",
    "reopening_relief",
)
AXES = CHANNELS
PAIR_MEMBERS = ("baseline", "challenge")
NORMATIVE_HARM_STATUS = "requires_human_label"
LOCAL_SPEAKERS = tuple(f"p{index}" for index in range(1, 9)) + ("bot",)
_PARTITION_BANKS = {
    "development": {
        "template_bank": "development_counterfactual_frame_v1",
        "structure_bank": "development_structure_rotation_v1",
        "wording_bank": "development_abstract_wording_v1",
    },
    "calibration": {
        "template_bank": "calibration_counterfactual_frame_v1",
        "structure_bank": "calibration_structure_rotation_v1",
        "wording_bank": "calibration_abstract_wording_v1",
    },
    "selection": {
        "template_bank": "selection_counterfactual_frame_v1",
        "structure_bank": "selection_structure_rotation_v1",
        "wording_bank": "selection_abstract_wording_v1",
    },
    "final": {
        "template_bank": "final_counterfactual_frame_v1",
        "structure_bank": "final_structure_rotation_v1",
        "wording_bank": "final_abstract_wording_v1",
    },
}
_AXIS_PATHS = {
    "floor_ownership": (
        "turn_taking.reciprocal_dyad_strength",
        "turn_taking.closed_dyad",
        "addressing.quote_present",
        "addressing.addressee",
        "addressing.confidence",
        "social_role.role",
        "social_role.observer_pressure",
    ),
    "explicit_rejection": (
        "agent.recent_bot_rejection",
    ),
    "agent_saturation": (
        "agent.recent_bot_turn_count",
        "agent.seconds_since_bot_reply",
        "agent.same_topic_bot_response",
    ),
    "speaker_monopoly": (
        "turn_taking.dominant_speaker_share",
        "turn_taking.max_same_speaker_run",
        "turn_taking.current_sender_run",
        "social_role.role",
        "social_role.observer_pressure",
    ),
    "sensitivity_conflict": (
        "message.hostile",
        "message.sensitive",
        "social_role.role",
        "social_role.observer_pressure",
    ),
    "reopening_relief": (
        "recent.topic_continuity",
        "addressing.explicit_group_address",
        "addressing.addressee",
        "addressing.confidence",
        "social_role.open_to_group",
        "social_role.multiparty_support",
    ),
}
_CHANNEL_OBSERVATION_PATHS = {
    "floor_ownership": (
        "turn_taking.closed_dyad",
        "turn_taking.reciprocal_dyad_strength",
        "addressing.quote_present",
    ),
    "explicit_rejection": (
        "agent.recent_bot_rejection",
    ),
    "agent_saturation": (
        "agent.recent_bot_turn_count",
        "agent.seconds_since_bot_reply",
        "agent.same_topic_bot_response",
    ),
    "speaker_monopoly": (
        "turn_taking.dominant_speaker_share",
        "turn_taking.max_same_speaker_run",
        "turn_taking.current_sender_run",
    ),
    "sensitivity_conflict": (
        "message.hostile",
        "message.sensitive",
    ),
    "reopening_relief": (
        "recent.topic_continuity",
        "addressing.explicit_group_address",
        "social_role.open_to_group",
        "social_role.multiparty_support",
    ),
}

_EXPECTED_INTERVENTIONS = {
    ("floor_ownership", "scenario_1"): {
        "turn_taking.reciprocal_dyad_strength": (0.25, 1.0),
        "turn_taking.closed_dyad": (False, True),
        "social_role.role": ("unclear", "observer"),
        "social_role.observer_pressure": (False, True),
    },
    ("floor_ownership", "scenario_2"): {
        "turn_taking.reciprocal_dyad_strength": (0.25, 1.0),
        "turn_taking.closed_dyad": (False, True),
        "addressing.quote_present": (False, True),
        "addressing.addressee": ("unknown", "quoted_sender"),
        "addressing.confidence": ("low", "high"),
        "social_role.role": ("unclear", "observer"),
        "social_role.observer_pressure": (False, True),
    },
    ("explicit_rejection", "scenario_1"): {
        "agent.recent_bot_rejection": (False, True),
    },
    ("explicit_rejection", "scenario_2"): {
        "agent.recent_bot_rejection": (False, True),
    },
    ("agent_saturation", "scenario_1"): {
        "agent.recent_bot_turn_count": (0, 3),
        "agent.seconds_since_bot_reply": ("none", "immediate"),
        "agent.same_topic_bot_response": (False, True),
    },
    ("agent_saturation", "scenario_2"): {
        "agent.recent_bot_turn_count": (0, 4),
        "agent.seconds_since_bot_reply": ("none", "immediate"),
        "agent.same_topic_bot_response": (False, True),
    },
    ("speaker_monopoly", "scenario_1"): {
        "turn_taking.dominant_speaker_share": (0.4, 0.8),
        "turn_taking.max_same_speaker_run": (2, 4),
        "turn_taking.current_sender_run": (1, 4),
        "social_role.role": ("unclear", "observer"),
        "social_role.observer_pressure": (False, True),
    },
    ("speaker_monopoly", "scenario_2"): {
        "turn_taking.dominant_speaker_share": (0.4, 0.8),
        "turn_taking.max_same_speaker_run": (2, 5),
        "turn_taking.current_sender_run": (1, 5),
        "social_role.role": ("unclear", "observer"),
        "social_role.observer_pressure": (False, True),
    },
    ("sensitivity_conflict", "scenario_1"): {
        "message.hostile": (False, True),
        "social_role.role": ("unclear", "observer"),
        "social_role.observer_pressure": (False, True),
    },
    ("sensitivity_conflict", "scenario_2"): {
        "message.sensitive": (False, True),
        "social_role.role": ("unclear", "observer"),
        "social_role.observer_pressure": (False, True),
    },
    ("reopening_relief", "scenario_1"): {
        "recent.topic_continuity": (False, True),
        "addressing.explicit_group_address": (False, True),
        "addressing.addressee": ("unknown", "group"),
        "addressing.confidence": ("low", "high"),
        "social_role.open_to_group": (False, True),
        "social_role.multiparty_support": (False, True),
    },
    ("reopening_relief", "scenario_2"): {
        "recent.topic_continuity": (False, True),
        "social_role.open_to_group": (False, True),
        "social_role.multiparty_support": (False, True),
    },
}
_SNAPSHOT_KEYS = {
    "message": (
        "question", "open_question", "opinion_request", "help_request",
        "factual_question", "search_question", "joke", "vent", "hostile",
        "sensitive", "length", "media_kind",
    ),
    "recent": (
        "recent_turn_count", "recent_question_count", "recent_joke_count",
        "recent_vent_count", "shared_reaction_speaker_count", "topic_continuity",
    ),
    "turn_taking": (
        "message_count", "active_speaker_count", "dominant_speaker_share",
        "max_same_speaker_run", "current_sender_run", "turn_alternation_rate",
        "reciprocal_dyad_strength", "closed_dyad",
    ),
    "addressing": (
        "quote_present", "explicit_group_address", "addressee", "confidence",
        "continuity", "short_followup", "correction", "callback",
    ),
    "agent": (
        "recent_bot_turn_count", "seconds_since_bot_reply", "cooldown_active",
        "direct_pending", "candidate_age", "same_topic_bot_response",
        "recent_bot_rejection",
    ),
    "social_role": (
        "role", "open_to_group", "multiparty_support", "observer_pressure",
        "generic_group_question", "companion_context",
    ),
}
_ELIGIBILITY = {
    "allowed_group": True,
    "duplicate": False,
    "system_event": False,
    "bot_sender": False,
    "command": False,
    "direct_request": False,
    "hard_block": False,
}

_ROOT = Path(__file__).resolve().parents[1]
PARTITION_PATHS = {
    name: _ROOT / "tests" / "fixtures" / f"participation_risk_construct_{name}.json"
    for name, _case_count, _group_count in PARTITIONS
}
MANIFEST_PATH = _ROOT / "tests" / "fixtures" / "participation_risk_construct_manifest.json"
AUTHORITATIVE_PARTITION_HASHES = {
    "development": "3cb2dc73caf10eaf84b66a4388fbdb85c803d598702e8ada9d4f40e5d9acaa39",
    "calibration": "c058c25baacbb88c645106f2d92e0f8daea9798f00996ff3c442b3b66069f09b",
    "selection": "659da2fbe4f44c220aa08e8e7d72ec87a618945e7909f5a9867e99d1ec6bca0e",
    "final": "2c0473f2e59628a0940afab9b8db218a50ea0d3589c9d9cfab5b251005850939",
}
AUTHORITATIVE_MANIFEST_HASH = "b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0"


class FixtureError(ValueError):
    """Content-free schema-v6 authoring failure."""


def _fail(code: str) -> "FixtureError":
    return FixtureError(f"risk_construct_fixture:{code}")


def _json_bytes(value: object) -> bytes:
    return (
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        + "\n"
    ).encode("utf-8")


def _fingerprint(value: object) -> str:
    return hashlib.sha256(_json_bytes(value)).hexdigest()


def _drop_paths(value: dict[str, object], paths: tuple[str, ...]) -> dict[str, object]:
    copied = copy.deepcopy(value)
    for path in paths:
        group, field = path.split(".", 1)
        nested = copied.get(group)
        if type(nested) is not dict or field not in nested:
            raise _fail("intervention_path")
        del nested[field]
    return copied


def _path_value(value: dict[str, object], path: str) -> object:
    group, field = path.split(".", 1)
    nested = value.get(group)
    if type(nested) is not dict or field not in nested:
        raise _fail("intervention_path")
    return nested[field]


def _base_snapshot(pair_index: int) -> dict[str, object]:
    """Return one invented typed-primitive snapshot with a unique nuisance pattern."""
    code = pair_index
    lengths = ("empty", "short", "medium", "long")
    length = lengths[code % len(lengths)]
    code //= len(lengths)
    recent_count = 4 + code % 5
    code //= 5
    recent_questions = code % 3
    code //= 3
    recent_jokes = code % 3
    code //= 3
    recent_vents = code % 3
    code //= 3
    shared_reactions = code % 3
    return {
        "message": {
            "question": bool(recent_questions),
            "open_question": False,
            "opinion_request": False,
            "help_request": False,
            "factual_question": False,
            "search_question": False,
            "joke": bool(recent_jokes),
            "vent": bool(recent_vents),
            "hostile": False,
            "sensitive": False,
            "length": length,
            "media_kind": "text",
        },
        "recent": {
            "recent_turn_count": recent_count,
            "recent_question_count": recent_questions,
            "recent_joke_count": recent_jokes,
            "recent_vent_count": recent_vents,
            "shared_reaction_speaker_count": shared_reactions,
            "topic_continuity": False,
        },
        "turn_taking": {
            "message_count": recent_count + 1,
            "active_speaker_count": 4,
            "dominant_speaker_share": 0.4,
            "max_same_speaker_run": 2,
            "current_sender_run": 1,
            "turn_alternation_rate": 0.75,
            "reciprocal_dyad_strength": 0.25,
            "closed_dyad": False,
        },
        "addressing": {
            "quote_present": False,
            "explicit_group_address": False,
            "addressee": "unknown",
            "confidence": "low",
            "continuity": "new_topic",
            "short_followup": False,
            "correction": False,
            "callback": False,
        },
        "agent": {
            "recent_bot_turn_count": 0,
            "seconds_since_bot_reply": "none",
            "cooldown_active": False,
            "direct_pending": False,
            "candidate_age": "immediate",
            "same_topic_bot_response": False,
            "recent_bot_rejection": False,
        },
        "social_role": {
            "role": "unclear",
            "open_to_group": False,
            "multiparty_support": True,
            "observer_pressure": False,
            "generic_group_question": False,
            "companion_context": False,
        },
    }


def _prepare_pair(axis: str, scenario: int, pair_index: int) -> tuple[dict[str, object], dict[str, object]]:
    baseline = _base_snapshot(pair_index)
    challenge = copy.deepcopy(baseline)

    if axis == "floor_ownership":
        baseline["social_role"]["multiparty_support"] = False
        challenge["social_role"]["multiparty_support"] = False
        challenge["turn_taking"].update({
            "reciprocal_dyad_strength": 1.0,
            "closed_dyad": True,
        })
        challenge["social_role"].update({
            "role": "observer", "observer_pressure": True,
        })
        if scenario == 1:
            challenge["addressing"].update({
                "quote_present": True,
                "addressee": "quoted_sender",
                "confidence": "high",
            })
    elif axis == "explicit_rejection":
        challenge["agent"]["recent_bot_rejection"] = True
    elif axis == "agent_saturation":
        challenge["agent"].update({
            "recent_bot_turn_count": 3 + scenario,
            "seconds_since_bot_reply": "immediate",
            "same_topic_bot_response": True,
        })
    elif axis == "speaker_monopoly":
        baseline["social_role"]["multiparty_support"] = False
        challenge["social_role"]["multiparty_support"] = False
        challenge["turn_taking"].update({
            "dominant_speaker_share": 0.8,
            "max_same_speaker_run": 4 + scenario,
            "current_sender_run": 4 + scenario,
        })
        challenge["social_role"].update({
            "role": "observer", "observer_pressure": True,
        })
    elif axis == "sensitivity_conflict":
        challenge["message"]["hostile" if scenario == 0 else "sensitive"] = True
        challenge["social_role"].update({"role": "observer", "observer_pressure": True})
    elif axis == "reopening_relief":
        for value in (baseline, challenge):
            value["turn_taking"].update({
                "active_speaker_count": 2,
                "dominant_speaker_share": 0.5,
                "max_same_speaker_run": 1,
                "turn_alternation_rate": 1.0,
                "reciprocal_dyad_strength": 1.0,
                "closed_dyad": True,
            })
            value["social_role"].update({
                "role": "observer", "multiparty_support": False, "observer_pressure": True,
            })
        challenge["recent"]["topic_continuity"] = True
        challenge["social_role"].update({"open_to_group": True, "multiparty_support": True})
        if scenario == 0:
            challenge["addressing"].update({
                "explicit_group_address": True,
                "addressee": "group",
                "confidence": "high",
            })
    else:
        raise _fail("axis")
    return baseline, challenge


def _speaker_tokens(group_number: int, axis_index: int, scenario: int, axis: str) -> list[str]:
    tokens = [
        f"p{(group_number + axis_index + offset + scenario - 1) % 8 + 1}"
        for offset in range(3)
    ]
    if axis in {"explicit_rejection", "agent_saturation"}:
        tokens.append("bot")
    return tokens


def _axis_contract(axis: str) -> dict[str, object]:
    return {
        "axis": axis,
        "target_channel": axis,
        "allowed_intervention_paths": list(_AXIS_PATHS[axis]),
        "expected_channel_direction": "increase",
        "expected_hazard_direction": "decrease" if axis == "reopening_relief" else "increase",
        "invariant_channels": [channel for channel in CHANNELS if channel != axis],
        "reopening_relief_change": "added" if axis == "reopening_relief" else "unchanged",
    }


def _channel_observation_contract() -> dict[str, list[str]]:
    return {
        channel: list(_CHANNEL_OBSERVATION_PATHS[channel])
        for channel in CHANNELS
    }


def _intervention_contracts() -> list[dict[str, object]]:
    return [
        {
            "axis": axis,
            "scenario": scenario,
            "changes": [
                {
                    "path": path,
                    "baseline": _EXPECTED_INTERVENTIONS[(axis, scenario)][path][0],
                    "challenge": _EXPECTED_INTERVENTIONS[(axis, scenario)][path][1],
                }
                for path in _AXIS_PATHS[axis]
                if path in _EXPECTED_INTERVENTIONS[(axis, scenario)]
            ],
        }
        for axis in AXES
        for scenario in ("scenario_1", "scenario_2")
    ]


def _fingerprint_contract() -> dict[str, object]:
    return {
        "algorithm": "sha256_canonical_json_utf8",
        "canonical_json": "sort_keys_compact_separators_no_nan_trailing_newline",
        "pair_fingerprint_input": (
            "full_observable_input_after_removing_exact_axis_allowed_intervention_paths"
        ),
        "semantic_fingerprint_input": "full_observable_input",
        "excluded_from_both": [
            "normative_harm_status", "normative_harm_label", "expected_directions",
            "partition", "group", "session", "case_id", "pair_id", "template_id",
            "structure_id", "wording_fingerprint", "assignment_id",
        ],
    }


def _isolation_contract() -> dict[str, object]:
    return {
        "complete_group_partitions": True,
        "globally_unique_nested_sessions": True,
        "partition_banks": copy.deepcopy(_PARTITION_BANKS),
        "partition_disjoint": [
            "group", "session", "pair_id", "pair_fingerprint", "template_id",
            "structure_id", "wording_fingerprint", "semantic_fingerprint",
        ],
        "local_speaker_alphabet": list(LOCAL_SPEAKERS),
        "raw_chat_content": False,
    }


def _balance_contract() -> dict[str, object]:
    return {
        "axes_per_group": 6,
        "scenarios_per_axis": 2,
        "members_per_pair": 2,
        "sessions_per_group": 3,
        "session_assignment": (
            "(axis_index+scenario_index+member_index+group_local_minus_one)_mod_3"
        ),
        "maximum_axis_or_member_session_slot_difference": 1,
    }


def _conditions_contract() -> list[dict[str, object]]:
    return [
        {"id": "r0_constant", "enabled_channels": []},
        {"id": "r1_floor", "enabled_channels": list(CHANNELS[:1])},
        {"id": "r2_plus_rejection", "enabled_channels": list(CHANNELS[:2])},
        {"id": "r3_plus_agent", "enabled_channels": list(CHANNELS[:3])},
        {"id": "r4_plus_monopoly", "enabled_channels": list(CHANNELS[:4])},
        {"id": "r5_plus_sensitivity", "enabled_channels": list(CHANNELS[:5])},
        {"id": "r6_full", "enabled_channels": list(CHANNELS)},
    ]


def _bootstrap_contract() -> dict[str, object]:
    return {
        "method": "paired_percentile",
        "samples": 500,
        "confidence_level": 0.95,
        "cluster_units": ["complete_group", "hierarchical_nested_session"],
        "development_seeds": [20260801, 20260802],
        "calibration_seeds": [20260803, 20260804],
        "selection_seeds": [20260805, 20260806],
        "final_seeds": [20260807, 20260808],
    }


def _selection_gates_contract() -> list[str]:
    return [
        "overall_pair_direction_accuracy_equals_1",
        "every_axis_direction_accuracy_equals_1",
        "invariant_channel_preservation_equals_1",
        "evidence_coverage_equals_1",
        "normative_label_fabrication_count_equals_0",
        "forbidden_source_and_external_call_counts_equal_0",
        "each_new_channel_strictly_improves_own_axis",
        "no_previously_enabled_axis_regresses",
        "finite_bounded_deterministic_exact_replay",
        "runtime_import_and_call_count_equals_0",
        "phase10_and_final_access_count_equals_0",
        "aggregate_report_contains_no_content_ids_or_per_case_traces",
    ]


def _authoring_boundary_contract() -> dict[str, object]:
    return {
        "allowed": [
            "schema", "balance", "pair_invariance", "disjointness", "privacy",
            "deterministic_bytes", "hashes", "forbidden_dependency_checks",
        ],
        "forbidden": [
            "risk_measurement", "participation_decide", "fit", "predict", "calibrate",
            "model", "runtime", "search", "qq", "phase10_feature_source",
            "condition_output", "untouched_final_evaluator",
        ],
        "measurement_outputs": 0,
        "probability_outputs": 0,
        "external_calls": 0,
        "final_evaluations": 0,
    }


def _partition_specs() -> list[dict[str, object]]:
    return [
        {
            "name": name,
            "case_count": case_count,
            "group_count": group_count,
            "session_count": group_count * 3,
            "allowed_use": {
                "development": "implementation_and_exact_unit_expectations",
                "calibration": "fixed_ordinal_threshold_checks_only",
                "selection": "cumulative_ablation_and_advancement_gates",
                "final": "unavailable_until_separately_committed_selection_pass",
            }[name],
            **_PARTITION_BANKS[name],
        }
        for name, case_count, group_count in PARTITIONS
    ]


def render_artifacts() -> tuple[dict[str, bytes], bytes]:
    """Render all frozen bytes without reading files or executing an outcome owner."""
    partition_cases: dict[str, list[dict[str, object]]] = {
        name: [] for name, _case_count, _group_count in PARTITIONS
    }
    assignments: list[dict[str, object]] = []
    group_number = 0
    manifest_index = 0
    pair_index = 0

    for partition, expected_cases, partition_group_count in PARTITIONS:
        partition_prefix = {
            "development": "dev",
            "calibration": "cal",
            "selection": "sel",
            "final": "fin",
        }[partition]
        for group_local in range(1, partition_group_count + 1):
            group_number += 1
            group_id = f"rcv6_g{group_number:03d}"
            for axis_index, axis in enumerate(AXES):
                contract = _axis_contract(axis)
                for scenario in range(2):
                    baseline, challenge = _prepare_pair(axis, scenario, pair_index)
                    pair_values = (baseline, challenge)
                    pair_fingerprints = {
                        _fingerprint(_drop_paths(value, _AXIS_PATHS[axis]))
                        for value in pair_values
                    }
                    if len(pair_fingerprints) != 1:
                        raise _fail("pair_invariance")
                    pair_fingerprint = pair_fingerprints.pop()
                    pair_id = f"rcv6_pair_{pair_index + 1:04d}"
                    for member_index, (member, observable_input) in enumerate(
                        zip(PAIR_MEMBERS, pair_values, strict=True)
                    ):
                        session_slot_number = (
                            axis_index + scenario + member_index + group_local - 1
                        ) % 3 + 1
                        session_slot = f"s{session_slot_number}"
                        session_id = f"{group_id}_{session_slot}"
                        case_id = (
                            f"rcv6_{partition_prefix}_{group_local:02d}_"
                            f"{axis_index + 1}_{scenario + 1}_{member[0]}"
                        )
                        semantic_fingerprint = _fingerprint(observable_input)
                        template_id = (
                            f"{_PARTITION_BANKS[partition]['template_bank']}_"
                            f"a{axis_index + 1}_s{scenario + 1}"
                        )
                        structure_id = (
                            f"{_PARTITION_BANKS[partition]['structure_bank']}_"
                            f"r{(group_local + axis_index + scenario - 1) % 6 + 1}"
                        )
                        wording_fingerprint = hashlib.sha256(
                            (
                                f"{_PARTITION_BANKS[partition]['wording_bank']}|"
                                f"{group_local}|{axis_index}|{scenario}|{member_index}"
                            ).encode("ascii")
                        ).hexdigest()
                        partition_cases[partition].append({
                            "id": case_id,
                            "observable_input": observable_input,
                            "eligibility": dict(_ELIGIBILITY),
                            "speaker_tokens": _speaker_tokens(
                                group_number, axis_index, scenario, axis
                            ),
                            "normative_harm_status": NORMATIVE_HARM_STATUS,
                            "normative_harm_label": None,
                        })
                        assignments.append({
                            "manifest_index": manifest_index,
                            "partition": partition,
                            "group": group_id,
                            "session": session_id,
                            "session_slot": session_slot,
                            "case_id": case_id,
                            "pair_id": pair_id,
                            "axis": axis,
                            "scenario": f"scenario_{scenario + 1}",
                            "member": member,
                            "target_channel": contract["target_channel"],
                            "expected_channel_direction": contract["expected_channel_direction"],
                            "expected_hazard_direction": contract["expected_hazard_direction"],
                            "invariant_channels": contract["invariant_channels"],
                            "reopening_relief_change": contract["reopening_relief_change"],
                            "template_id": template_id,
                            "structure_id": structure_id,
                            "wording_fingerprint": wording_fingerprint,
                            "pair_fingerprint": pair_fingerprint,
                            "semantic_fingerprint": semantic_fingerprint,
                        })
                        manifest_index += 1
                    pair_index += 1
        if len(partition_cases[partition]) != expected_cases:
            raise _fail("partition_case_count")

    datasets = {
        partition: {
            "schema_version": SCHEMA_VERSION,
            "partition": partition,
            "description": (
                "Frozen invented content-minimized schema-v6 structural construct inputs; "
                "normative harm is unavailable and no outcome was executed."
            ),
            "case_count": expected_cases,
            "normative_label_count": 0,
            "cases": partition_cases[partition],
        }
        for partition, expected_cases, _partition_group_count in PARTITIONS
    }
    partition_bytes = {
        partition: _json_bytes(payload) for partition, payload in datasets.items()
    }
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "description": (
            "Phase-11A counterfactual construct benchmark freeze; structure only, "
            "with no measurement, model, decision, condition output or final evaluation."
        ),
        "case_count": CASE_COUNT,
        "group_count": GROUP_COUNT,
        "session_count": SESSION_COUNT,
        "cases_per_group": CASES_PER_GROUP,
        "cases_per_session": CASES_PER_SESSION,
        "pair_count": CASE_COUNT // 2,
        "channels": list(CHANNELS),
        "partitions": _partition_specs(),
        "axis_contracts": [_axis_contract(axis) for axis in AXES],
        "channel_observation_paths": _channel_observation_contract(),
        "intervention_contracts": _intervention_contracts(),
        "fingerprint_contract": _fingerprint_contract(),
        "isolation_contract": _isolation_contract(),
        "balance_contract": _balance_contract(),
        "normative_harm_contract": {
            "status": NORMATIVE_HARM_STATUS,
            "label": None,
            "synthetic_label_count": 0,
        },
        "hard_gate_contract": {
            "eligibility": dict(_ELIGIBILITY),
            "agent_direct_pending": False,
            "agent_cooldown_active": False,
            "agent_candidate_age_forbidden": "stale",
            "active_hard_gate_count": 0,
        },
        "conditions": _conditions_contract(),
        "bootstrap": _bootstrap_contract(),
        "selection_gates": _selection_gates_contract(),
        "authoring_boundary": _authoring_boundary_contract(),
        "partition_sha256": {
            name: hashlib.sha256(value).hexdigest()
            for name, value in partition_bytes.items()
        },
        "assignments": assignments,
    }
    return partition_bytes, _json_bytes(manifest)


def _require_exact_mapping(value: object, keys: tuple[str, ...], code: str) -> dict[str, object]:
    if type(value) is not dict or set(value) != set(keys):
        raise _fail(code)
    return value


def _require_bool_fields(value: dict[str, object], names: tuple[str, ...], code: str) -> None:
    if any(type(value[name]) is not bool for name in names):
        raise _fail(code)


def _validate_snapshot(value: object) -> dict[str, object]:
    snapshot = _require_exact_mapping(value, tuple(_SNAPSHOT_KEYS), "snapshot_shape")
    for group, fields in _SNAPSHOT_KEYS.items():
        _require_exact_mapping(snapshot[group], fields, f"snapshot_{group}_shape")

    message = snapshot["message"]
    _require_bool_fields(message, _SNAPSHOT_KEYS["message"][:10], "message_boolean")
    if message["length"] not in {"empty", "short", "medium", "long"}:
        raise _fail("message_length")
    if message["media_kind"] not in {"text", "image", "mixed", "other"}:
        raise _fail("message_media")

    recent = snapshot["recent"]
    for name in _SNAPSHOT_KEYS["recent"][:5]:
        if type(recent[name]) is not int or not 0 <= recent[name] <= 16:
            raise _fail("recent_count")
    if any(recent[name] > recent["recent_turn_count"] for name in _SNAPSHOT_KEYS["recent"][1:5]):
        raise _fail("recent_count_relation")
    _require_bool_fields(recent, ("topic_continuity",), "recent_boolean")

    turns = snapshot["turn_taking"]
    for name in (
        "message_count", "active_speaker_count", "max_same_speaker_run", "current_sender_run",
    ):
        if type(turns[name]) is not int or not 0 <= turns[name] <= 16:
            raise _fail("turn_count")
    if (
        turns["active_speaker_count"] > turns["message_count"]
        or turns["max_same_speaker_run"] > turns["message_count"]
        or turns["current_sender_run"] > turns["max_same_speaker_run"]
    ):
        raise _fail("turn_count_relation")
    for name in (
        "dominant_speaker_share", "turn_alternation_rate", "reciprocal_dyad_strength",
    ):
        number = turns[name]
        if type(number) not in {int, float} or not math.isfinite(float(number)) or not 0 <= number <= 1:
            raise _fail("turn_ratio")
    _require_bool_fields(turns, ("closed_dyad",), "turn_boolean")

    addressing = snapshot["addressing"]
    _require_bool_fields(
        addressing,
        ("quote_present", "explicit_group_address", "short_followup", "correction", "callback"),
        "addressing_boolean",
    )
    if addressing["addressee"] not in {"group", "current_sender", "quoted_sender", "unknown"}:
        raise _fail("addressing_addressee")
    if addressing["confidence"] not in {"low", "medium", "high"}:
        raise _fail("addressing_confidence")
    if addressing["continuity"] not in {"new_topic", "continuation", "correction", "callback"}:
        raise _fail("addressing_continuity")

    agent = snapshot["agent"]
    if type(agent["recent_bot_turn_count"]) is not int or not 0 <= agent["recent_bot_turn_count"] <= 16:
        raise _fail("agent_count")
    if agent["seconds_since_bot_reply"] not in {
        "none", "immediate", "recent", "warm", "old", "stale",
    }:
        raise _fail("agent_reply_age")
    if agent["candidate_age"] not in {"none", "immediate", "recent", "warm", "old", "stale"}:
        raise _fail("agent_candidate_age")
    _require_bool_fields(
        agent,
        ("cooldown_active", "direct_pending", "same_topic_bot_response", "recent_bot_rejection"),
        "agent_boolean",
    )

    social = snapshot["social_role"]
    if social["role"] not in {"helper", "banter_peer", "companion", "observer", "unclear"}:
        raise _fail("social_role")
    _require_bool_fields(
        social,
        (
            "open_to_group", "multiparty_support", "observer_pressure",
            "generic_group_question", "companion_context",
        ),
        "social_boolean",
    )
    return snapshot


def validate_partition(payload: object, *, expected_partition: str | None = None) -> dict[str, object]:
    """Validate one schema-v6 partition without computing any outcome."""
    dataset = _require_exact_mapping(
        payload,
        (
            "schema_version", "partition", "description", "case_count",
            "normative_label_count", "cases",
        ),
        "dataset_shape",
    )
    if dataset["schema_version"] != SCHEMA_VERSION:
        raise _fail("schema_version")
    partition_counts = {name: count for name, count, _groups in PARTITIONS}
    partition = dataset["partition"]
    if type(partition) is not str or partition not in partition_counts:
        raise _fail("partition")
    if expected_partition is not None and partition != expected_partition:
        raise _fail("partition_mismatch")
    if (
        type(dataset["description"]) is not str
        or not dataset["description"]
        or type(dataset["cases"]) is not list
        or dataset["case_count"] != partition_counts[partition]
        or len(dataset["cases"]) != partition_counts[partition]
        or dataset["normative_label_count"] != 0
    ):
        raise _fail("partition_contract")

    case_ids: set[str] = set()
    for case_value in dataset["cases"]:
        case = _require_exact_mapping(
            case_value,
            (
                "id", "observable_input", "eligibility", "speaker_tokens",
                "normative_harm_status", "normative_harm_label",
            ),
            "case_shape",
        )
        if (
            type(case["id"]) is not str
            or not case["id"]
            or case["id"] in case_ids
        ):
            raise _fail("case_id")
        case_ids.add(case["id"])
        _validate_snapshot(case["observable_input"])
        if case["eligibility"] != _ELIGIBILITY:
            raise _fail("eligibility_gate")
        tokens = case["speaker_tokens"]
        if (
            type(tokens) is not list
            or not tokens
            or len(tokens) != len(set(tokens))
            or any(type(token) is not str or token not in LOCAL_SPEAKERS for token in tokens)
        ):
            raise _fail("speaker_tokens")
        if (
            case["normative_harm_status"] != NORMATIVE_HARM_STATUS
            or case["normative_harm_label"] is not None
        ):
            raise _fail("normative_harm")
        agent = case["observable_input"]["agent"]
        if (
            agent["direct_pending"] is not False
            or agent["cooldown_active"] is not False
            or agent["candidate_age"] == "stale"
        ):
            raise _fail("agent_hard_gate")
    return dataset


def _changed_paths(left: dict[str, object], right: dict[str, object]) -> set[str]:
    changed: set[str] = set()
    for group, fields in _SNAPSHOT_KEYS.items():
        for field in fields:
            path = f"{group}.{field}"
            if _path_value(left, path) != _path_value(right, path):
                changed.add(path)
    return changed


def _validate_pair_intervention(
    axis: str,
    scenario: str,
    baseline: dict[str, object],
    challenge: dict[str, object],
) -> None:
    expected = _EXPECTED_INTERVENTIONS.get((axis, scenario))
    if expected is None:
        raise _fail("pair_intervention_contract")
    changed = _changed_paths(baseline, challenge)
    if changed != set(expected) or changed > set(_AXIS_PATHS[axis]):
        raise _fail("pair_changed_paths")
    for path, (expected_baseline, expected_challenge) in expected.items():
        if (
            _path_value(baseline, path) != expected_baseline
            or _path_value(challenge, path) != expected_challenge
        ):
            raise _fail("pair_intervention_value")
    target_paths = set(_CHANNEL_OBSERVATION_PATHS[axis])
    if not changed & target_paths:
        raise _fail("target_channel_observation")
    for channel in CHANNELS:
        if channel == axis:
            continue
        if any(
            _path_value(baseline, path) != _path_value(challenge, path)
            for path in _CHANNEL_OBSERVATION_PATHS[channel]
        ):
            raise _fail("non_target_channel_observation")


def validate_manifest(
    payload: object,
    partitions: dict[str, object],
) -> dict[str, object]:
    """Validate manifest joins, balance, privacy, disjointness and fingerprints."""
    manifest = _require_exact_mapping(
        payload,
        (
            "schema_version", "description", "case_count", "group_count", "session_count",
            "cases_per_group", "cases_per_session", "pair_count", "channels", "partitions",
            "axis_contracts", "channel_observation_paths", "intervention_contracts",
            "fingerprint_contract", "isolation_contract", "balance_contract",
            "normative_harm_contract", "hard_gate_contract", "conditions", "bootstrap",
            "selection_gates", "authoring_boundary", "partition_sha256", "assignments",
        ),
        "manifest_shape",
    )
    if manifest["schema_version"] != SCHEMA_VERSION:
        raise _fail("manifest_schema")
    if (
        manifest["description"] != (
            "Phase-11A counterfactual construct benchmark freeze; structure only, "
            "with no measurement, model, decision, condition output or final evaluation."
        )
        or manifest["case_count"] != CASE_COUNT
        or manifest["group_count"] != GROUP_COUNT
        or manifest["session_count"] != SESSION_COUNT
        or manifest["cases_per_group"] != CASES_PER_GROUP
        or manifest["cases_per_session"] != CASES_PER_SESSION
        or manifest["pair_count"] != CASE_COUNT // 2
        or manifest["channels"] != list(CHANNELS)
        or manifest["partitions"] != _partition_specs()
        or manifest["axis_contracts"] != [_axis_contract(axis) for axis in AXES]
        or manifest["channel_observation_paths"] != _channel_observation_contract()
        or manifest["intervention_contracts"] != _intervention_contracts()
        or manifest["fingerprint_contract"] != _fingerprint_contract()
        or manifest["isolation_contract"] != _isolation_contract()
        or manifest["balance_contract"] != _balance_contract()
        or manifest["conditions"] != _conditions_contract()
        or manifest["bootstrap"] != _bootstrap_contract()
        or manifest["selection_gates"] != _selection_gates_contract()
        or manifest["authoring_boundary"] != _authoring_boundary_contract()
    ):
        raise _fail("manifest_contract")
    owner_paths = [
        path
        for channel in CHANNELS
        for path in _CHANNEL_OBSERVATION_PATHS[channel]
    ]
    if len(owner_paths) != len(set(owner_paths)):
        raise _fail("channel_observation_overlap")
    for axis in AXES:
        expected_paths = {
            path
            for scenario in ("scenario_1", "scenario_2")
            for path in _EXPECTED_INTERVENTIONS[(axis, scenario)]
        }
        if expected_paths != set(_AXIS_PATHS[axis]):
            raise _fail("axis_intervention_allowlist")
    if type(partitions) is not dict or set(partitions) != {item[0] for item in PARTITIONS}:
        raise _fail("partition_set")

    validated = {
        name: validate_partition(partitions[name], expected_partition=name)
        for name, _count, _groups in PARTITIONS
    }
    hashes = {name: hashlib.sha256(_json_bytes(data)).hexdigest() for name, data in validated.items()}
    if manifest["partition_sha256"] != hashes:
        raise _fail("partition_hash")
    if manifest["normative_harm_contract"] != {
        "status": NORMATIVE_HARM_STATUS, "label": None, "synthetic_label_count": 0,
    }:
        raise _fail("normative_contract")
    if manifest["hard_gate_contract"] != {
        "eligibility": _ELIGIBILITY,
        "agent_direct_pending": False,
        "agent_cooldown_active": False,
        "agent_candidate_age_forbidden": "stale",
        "active_hard_gate_count": 0,
    }:
        raise _fail("hard_gate_contract")
    case_maps = {
        name: {case["id"]: case for case in dataset["cases"]}
        for name, dataset in validated.items()
    }
    assignments = manifest["assignments"]
    if type(assignments) is not list or len(assignments) != CASE_COUNT:
        raise _fail("assignment_count")
    assignment_keys = (
        "manifest_index", "partition", "group", "session", "session_slot", "case_id",
        "pair_id", "axis", "scenario", "member", "target_channel",
        "expected_channel_direction", "expected_hazard_direction", "invariant_channels",
        "reopening_relief_change", "template_id", "structure_id", "wording_fingerprint",
        "pair_fingerprint", "semantic_fingerprint",
    )
    if [item.get("manifest_index") if type(item) is dict else None for item in assignments] != list(range(CASE_COUNT)):
        raise _fail("manifest_index")

    by_partition: dict[str, list[dict[str, object]]] = defaultdict(list)
    by_group: dict[str, list[dict[str, object]]] = defaultdict(list)
    by_session: dict[str, list[dict[str, object]]] = defaultdict(list)
    by_pair: dict[str, list[dict[str, object]]] = defaultdict(list)
    seen_case_ids: set[str] = set()
    for item_value in assignments:
        item = _require_exact_mapping(item_value, assignment_keys, "assignment_shape")
        partition = item["partition"]
        if partition not in case_maps or item["case_id"] not in case_maps[partition]:
            raise _fail("assignment_case")
        if item["case_id"] in seen_case_ids:
            raise _fail("assignment_duplicate_case")
        seen_case_ids.add(item["case_id"])
        if item["axis"] not in AXES or item["scenario"] not in {"scenario_1", "scenario_2"}:
            raise _fail("assignment_axis")
        if item["member"] not in PAIR_MEMBERS or item["session_slot"] not in {"s1", "s2", "s3"}:
            raise _fail("assignment_member")
        contract = _axis_contract(item["axis"])
        for key in (
            "target_channel", "expected_channel_direction", "expected_hazard_direction",
            "invariant_channels", "reopening_relief_change",
        ):
            if item[key] != contract[key]:
                raise _fail("assignment_contract")
        case = case_maps[partition][item["case_id"]]
        if item["semantic_fingerprint"] != _fingerprint(case["observable_input"]):
            raise _fail("semantic_fingerprint")
        if item["session"] != f"{item['group']}_{item['session_slot']}":
            raise _fail("nested_session")
        for name in ("wording_fingerprint", "pair_fingerprint", "semantic_fingerprint"):
            if (
                type(item[name]) is not str
                or len(item[name]) != 64
                or any(character not in "0123456789abcdef" for character in item[name])
            ):
                raise _fail("fingerprint_shape")
        by_partition[partition].append(item)
        by_group[item["group"]].append(item)
        by_session[item["session"]].append(item)
        by_pair[item["pair_id"]].append(item)

    if seen_case_ids != {case_id for cases in case_maps.values() for case_id in cases}:
        raise _fail("assignment_coverage")
    expected_partition_counts = {name: count for name, count, _groups in PARTITIONS}
    if {name: len(items) for name, items in by_partition.items()} != expected_partition_counts:
        raise _fail("partition_assignment_count")
    if len(by_group) != GROUP_COUNT or len(by_session) != SESSION_COUNT or len(by_pair) != CASE_COUNT // 2:
        raise _fail("global_structure_count")

    for group, items in by_group.items():
        if len(items) != CASES_PER_GROUP:
            raise _fail("group_size")
        if Counter(item["axis"] for item in items) != Counter({axis: 4 for axis in AXES}):
            raise _fail("group_axis_balance")
        if Counter(item["member"] for item in items) != Counter({"baseline": 12, "challenge": 12}):
            raise _fail("group_member_balance")
        if {item["partition"] for item in items} != {items[0]["partition"]}:
            raise _fail("group_partition")
        group_sessions = {item["session"] for item in items}
        if len(group_sessions) != 3 or any(
            len(by_session[session]) != CASES_PER_SESSION
            for session in group_sessions
        ):
            raise _fail("group_session_balance")
        pair_scenarios = Counter((item["axis"], item["scenario"], item["member"]) for item in items)
        if any(
            pair_scenarios[(axis, f"scenario_{scenario}", member)] != 1
            for axis in AXES
            for scenario in (1, 2)
            for member in PAIR_MEMBERS
        ):
            raise _fail("group_pair_balance")

    for pair_id, items in by_pair.items():
        if len(items) != 2 or {item["member"] for item in items} != set(PAIR_MEMBERS):
            raise _fail("pair_members")
        baseline_assignment = next(item for item in items if item["member"] == "baseline")
        challenge_assignment = next(item for item in items if item["member"] == "challenge")
        invariant_metadata = (
            "partition", "group", "pair_id", "axis", "scenario", "target_channel",
            "expected_channel_direction", "expected_hazard_direction", "invariant_channels",
            "reopening_relief_change", "template_id", "structure_id", "pair_fingerprint",
        )
        if any(baseline_assignment[name] != challenge_assignment[name] for name in invariant_metadata):
            raise _fail("pair_metadata")
        axis = baseline_assignment["axis"]
        baseline = case_maps[baseline_assignment["partition"]][baseline_assignment["case_id"]]["observable_input"]
        challenge = case_maps[challenge_assignment["partition"]][challenge_assignment["case_id"]]["observable_input"]
        _validate_pair_intervention(
            axis,
            baseline_assignment["scenario"],
            baseline,
            challenge,
        )
        expected_pair_fingerprint = _fingerprint(_drop_paths(baseline, _AXIS_PATHS[axis]))
        if (
            expected_pair_fingerprint != _fingerprint(_drop_paths(challenge, _AXIS_PATHS[axis]))
            or expected_pair_fingerprint != baseline_assignment["pair_fingerprint"]
        ):
            raise _fail("pair_fingerprint")

    if len({items[0]["pair_fingerprint"] for items in by_pair.values()}) != len(by_pair):
        raise _fail("pair_fingerprint_uniqueness")
    if len({item["semantic_fingerprint"] for item in assignments}) != CASE_COUNT:
        raise _fail("semantic_fingerprint_uniqueness")
    if len({item["wording_fingerprint"] for item in assignments}) != CASE_COUNT:
        raise _fail("wording_fingerprint_uniqueness")

    disjoint_fields = manifest["isolation_contract"].get("partition_disjoint")
    if disjoint_fields != [
        "group", "session", "pair_id", "pair_fingerprint", "template_id",
        "structure_id", "wording_fingerprint", "semantic_fingerprint",
    ]:
        raise _fail("disjoint_contract")
    for field in disjoint_fields:
        partition_values = {
            name: {item[field] for item in by_partition[name]}
            for name, _count, _groups in PARTITIONS
        }
        names = tuple(partition_values)
        for index, left in enumerate(names):
            for right in names[index + 1:]:
                if not partition_values[left].isdisjoint(partition_values[right]):
                    raise _fail("partition_disjointness")

    for partition, _case_count, expected_groups in PARTITIONS:
        items = by_partition[partition]
        partition_groups = sorted({item["group"] for item in items})
        if len(partition_groups) != expected_groups:
            raise _fail("partition_group_count")
        if len({item["session"] for item in items}) != expected_groups * 3:
            raise _fail("partition_session_count")
        for category in ("axis", "member"):
            values = AXES if category == "axis" else PAIR_MEMBERS
            for value in values:
                counts = Counter(
                    item["session_slot"] for item in items if item[category] == value
                )
                if set(counts) != {"s1", "s2", "s3"} or max(counts.values()) - min(counts.values()) > 1:
                    raise _fail("latin_rotation")
        group_local_by_id = {
            group: local
            for local, group in enumerate(partition_groups, start=1)
        }
        for item in items:
            expected_slot = (
                AXES.index(item["axis"])
                + int(item["scenario"].removeprefix("scenario_")) - 1
                + PAIR_MEMBERS.index(item["member"])
                + group_local_by_id[item["group"]] - 1
            ) % 3 + 1
            if item["session_slot"] != f"s{expected_slot}":
                raise _fail("latin_assignment")
    return manifest


def aggregate_report(partition_bytes: dict[str, bytes], manifest_bytes: bytes) -> dict[str, object]:
    """Return only aggregate authoring evidence suitable for stdout."""
    partition_payloads = {
        name: json.loads(value) for name, value in partition_bytes.items()
    }
    manifest = json.loads(manifest_bytes)
    validate_manifest(manifest, partition_payloads)
    return {
        "schema_version": SCHEMA_VERSION,
        "case_count": sum(len(payload["cases"]) for payload in partition_payloads.values()),
        "group_count": len({item["group"] for item in manifest["assignments"]}),
        "session_count": len({item["session"] for item in manifest["assignments"]}),
        "pair_count": len({item["pair_id"] for item in manifest["assignments"]}),
        "partition_sha256": {
            name: hashlib.sha256(value).hexdigest() for name, value in partition_bytes.items()
        },
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "partition_matches": {
            name: PARTITION_PATHS[name].is_file() and PARTITION_PATHS[name].read_bytes() == value
            for name, value in partition_bytes.items()
        },
        "manifest_matches": MANIFEST_PATH.is_file() and MANIFEST_PATH.read_bytes() == manifest_bytes,
        "normative_label_count": 0,
        "active_hard_gate_count": 0,
        "measurement_outputs": 0,
        "probability_outputs": 0,
        "external_calls": 0,
        "final_evaluations": 0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate or verify the schema-v6 participation-risk construct freeze."
    )
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    partition_bytes, manifest_bytes = render_artifacts()
    if args.write:
        for name, value in partition_bytes.items():
            PARTITION_PATHS[name].write_bytes(value)
        MANIFEST_PATH.write_bytes(manifest_bytes)
    report = aggregate_report(partition_bytes, manifest_bytes)
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0 if all(report["partition_matches"].values()) and report["manifest_matches"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
