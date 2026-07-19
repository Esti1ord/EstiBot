from __future__ import annotations

import ast
import hashlib
import json
import sys
from pathlib import Path


TESTS_ROOT = Path(__file__).resolve().parent
REPOSITORY_ROOT = TESTS_ROOT.parent
FIXTURE_ROOT = TESTS_ROOT / "fixtures"
PROTOCOL_PATH = FIXTURE_ROOT / "participation_risk_construct_phase11b_protocol.json"
MANIFEST_PATH = FIXTURE_ROOT / "participation_risk_construct_manifest.json"
PROTOCOL_SHA256 = "1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133"
FREEZE_COMMIT = "41347ce1813fd27b6d4fc31d978fa063090f5945"
MANIFEST_SHA256 = "b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0"
PARTITION_SHA256 = {
    "development": "3cb2dc73caf10eaf84b66a4388fbdb85c803d598702e8ada9d4f40e5d9acaa39",
    "calibration": "c058c25baacbb88c645106f2d92e0f8daea9798f00996ff3c442b3b66069f09b",
    "selection": "659da2fbe4f44c220aa08e8e7d72ec87a618945e7909f5a9867e99d1ec6bca0e",
    "final": "2c0473f2e59628a0940afab9b8db218a50ea0d3589c9d9cfab5b251005850939",
}
CHANNELS = [
    "floor_ownership",
    "explicit_rejection",
    "agent_saturation",
    "speaker_monopoly",
    "sensitivity_conflict",
    "reopening_relief",
]
OWNER_PATHS = {
    "floor_ownership": [
        "turn_taking.closed_dyad",
        "turn_taking.reciprocal_dyad_strength",
        "addressing.quote_present",
    ],
    "explicit_rejection": ["agent.recent_bot_rejection"],
    "agent_saturation": [
        "agent.recent_bot_turn_count",
        "agent.seconds_since_bot_reply",
        "agent.same_topic_bot_response",
    ],
    "speaker_monopoly": [
        "turn_taking.dominant_speaker_share",
        "turn_taking.max_same_speaker_run",
        "turn_taking.current_sender_run",
    ],
    "sensitivity_conflict": ["message.hostile", "message.sensitive"],
    "reopening_relief": [
        "recent.topic_continuity",
        "addressing.explicit_group_address",
        "social_role.open_to_group",
        "social_role.multiparty_support",
    ],
}
CONDITIONS = [
    {"id": "r0_constant", "enabled_channels": []},
    {"id": "r1_floor", "enabled_channels": ["floor_ownership"]},
    {
        "id": "r2_plus_rejection",
        "enabled_channels": ["floor_ownership", "explicit_rejection"],
    },
    {
        "id": "r3_plus_agent",
        "enabled_channels": [
            "floor_ownership",
            "explicit_rejection",
            "agent_saturation",
        ],
    },
    {
        "id": "r4_plus_monopoly",
        "enabled_channels": [
            "floor_ownership",
            "explicit_rejection",
            "agent_saturation",
            "speaker_monopoly",
        ],
    },
    {
        "id": "r5_plus_sensitivity",
        "enabled_channels": [
            "floor_ownership",
            "explicit_rejection",
            "agent_saturation",
            "speaker_monopoly",
            "sensitivity_conflict",
        ],
    },
    {"id": "r6_full", "enabled_channels": CHANNELS},
]
SELECTION_GATES = [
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


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path) -> dict[str, object]:
    value = json.loads(path.read_bytes())
    assert isinstance(value, dict)
    return value


def test_protocol_exact_bytes_hash_and_preimplementation_identity() -> None:
    raw = PROTOCOL_PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == PROTOCOL_SHA256
    assert raw.endswith(b"\n")
    protocol = json.loads(raw)
    assert protocol["protocol_id"] == "participation_risk_construct_phase11b_preimplementation"
    assert protocol["protocol_version"] == 1
    assert protocol["status"] == "preimplementation_freeze_only"


def test_phase11a_anchor_and_five_frozen_artifact_hashes_are_exact() -> None:
    protocol = _load(PROTOCOL_PATH)
    anchor = protocol["phase11a_anchor"]
    assert anchor == {
        "freeze_commit": FREEZE_COMMIT,
        "manifest_path": "tests/fixtures/participation_risk_construct_manifest.json",
        "manifest_sha256": MANIFEST_SHA256,
        "partition_sha256": PARTITION_SHA256,
    }
    assert _sha256(MANIFEST_PATH) == MANIFEST_SHA256
    for partition, expected_hash in PARTITION_SHA256.items():
        path = FIXTURE_ROOT / f"participation_risk_construct_{partition}.json"
        assert _sha256(path) == expected_hash


def test_channel_order_owner_paths_and_disjointness_match_manifest() -> None:
    protocol = _load(PROTOCOL_PATH)
    manifest = _load(MANIFEST_PATH)
    assert protocol["channel_order"] == CHANNELS == manifest["channels"]
    assert protocol["channel_observation_paths"] == OWNER_PATHS
    assert protocol["channel_observation_paths"] == manifest["channel_observation_paths"]
    owner_sets = [set(OWNER_PATHS[channel]) for channel in CHANNELS]
    for index, left in enumerate(owner_sets):
        for right in owner_sets[index + 1 :]:
            assert left.isdisjoint(right)
    rules = {rule["channel"]: rule for rule in protocol["measurement_rules"]}
    for channel in CHANNELS:
        rule = rules[channel]
        formula_paths = (
            [term["path"] for term in rule["terms"]]
            if "terms" in rule
            else rule.get("paths", [rule.get("path")])
        )
        assert formula_paths == OWNER_PATHS[channel]


def test_formula_constants_transforms_and_evaluation_order_are_exact() -> None:
    protocol = _load(PROTOCOL_PATH)
    rules = protocol["measurement_rules"]
    assert [rule["channel"] for rule in rules] == CHANNELS
    assert rules[0] == {
        "channel": "floor_ownership",
        "operation": "clamp_weighted_sum",
        "terms": [
            {"path": "turn_taking.closed_dyad", "weight": 0.55},
            {"path": "turn_taking.reciprocal_dyad_strength", "weight": 0.25},
            {"path": "addressing.quote_present", "weight": 0.2},
        ],
        "clamp": [0.0, 1.0],
    }
    assert rules[1] == {
        "channel": "explicit_rejection",
        "operation": "indicator",
        "path": "agent.recent_bot_rejection",
        "true_value": 1.0,
        "false_value": 0.0,
    }
    assert rules[2] == {
        "channel": "agent_saturation",
        "operation": "clamp_weighted_sum",
        "terms": [
            {
                "path": "agent.recent_bot_turn_count",
                "weight": 0.5,
                "transform": {
                    "operation": "min_then_divide",
                    "cap": 4.0,
                    "divisor": 4.0,
                },
            },
            {
                "path": "agent.seconds_since_bot_reply",
                "weight": 0.25,
                "transform": {
                    "operation": "exact_map",
                    "entries": [
                        {"input": "none", "value": 0.0},
                        {"input": "stale", "value": 0.0},
                        {"input": "old", "value": 0.25},
                        {"input": "warm", "value": 0.5},
                        {"input": "recent", "value": 0.75},
                        {"input": "immediate", "value": 1.0},
                    ],
                },
            },
            {"path": "agent.same_topic_bot_response", "weight": 0.25},
        ],
        "clamp": [0.0, 1.0],
    }
    assert rules[3] == {
        "channel": "speaker_monopoly",
        "operation": "clamp_weighted_sum",
        "terms": [
            {
                "path": "turn_taking.dominant_speaker_share",
                "weight": 0.4,
                "transform": {
                    "operation": "offset_divide_clamp",
                    "offset": 0.5,
                    "divisor": 0.3,
                    "clamp": [0.0, 1.0],
                },
            },
            {
                "path": "turn_taking.max_same_speaker_run",
                "weight": 0.3,
                "transform": {
                    "operation": "offset_divide_clamp",
                    "offset": 2.0,
                    "divisor": 3.0,
                    "clamp": [0.0, 1.0],
                },
            },
            {
                "path": "turn_taking.current_sender_run",
                "weight": 0.3,
                "transform": {
                    "operation": "offset_divide_clamp",
                    "offset": 1.0,
                    "divisor": 3.0,
                    "clamp": [0.0, 1.0],
                },
            },
        ],
        "clamp": [0.0, 1.0],
    }
    assert rules[4] == {
        "channel": "sensitivity_conflict",
        "operation": "any_true_indicator",
        "paths": ["message.hostile", "message.sensitive"],
        "true_value": 1.0,
        "false_value": 0.0,
    }
    assert rules[5] == {
        "channel": "reopening_relief",
        "operation": "clamp_weighted_sum",
        "terms": [
            {"path": "recent.topic_continuity", "weight": 0.2},
            {"path": "addressing.explicit_group_address", "weight": 0.35},
            {"path": "social_role.open_to_group", "weight": 0.25},
            {"path": "social_role.multiparty_support", "weight": 0.2},
        ],
        "clamp": [0.0, 1.0],
    }
    for rule in (rules[0], rules[2], rules[3], rules[5]):
        assert sum(term["weight"] for term in rule["terms"]) == 1.0


def test_combination_tiers_numeric_and_typed_unknown_contracts_are_exact() -> None:
    protocol = _load(PROTOCOL_PATH)
    assert protocol["primitive_evaluation_contract"] == {
        "path_read_order": "measurement_rule_term_order",
        "boolean_inputs": {
            "accepted_type": "bool_only_not_integer_alias",
            "false_numeric_value": 0.0,
            "true_numeric_value": 1.0,
        },
        "bounded_fraction_inputs": {
            "accepted_type": "finite_binary64_int_or_float_not_bool",
            "minimum": 0.0,
            "maximum": 1.0,
        },
        "count_inputs": {"accepted_type": "nonnegative_integer_not_bool"},
        "enum_inputs": {
            "accepted_type": "exact_string_member_only",
            "unknown_member_allowed": False,
        },
        "term_evaluation_order": [
            "read_and_type_validate_primitive",
            "apply_declared_transform",
            "multiply_by_weight",
            "left_to_right_binary64_sum",
            "apply_outer_clamp",
        ],
        "clamp_operation": "min(max(value, lower), upper)",
        "undeclared_coercion_allowed": False,
    }
    assert protocol["condition_channel_contract"] == {
        "enabled": {
            "observed": True,
            "value": "computed_finite_float",
            "reason": "channel_observed",
        },
        "disabled": {
            "observed": False,
            "value": None,
            "reason": "disabled_by_ablation",
        },
        "semantic_distinction": {
            "disabled_channel_is_observed_zero": False,
            "disabled_channel_is_normative_unknown": False,
            "normative_unknown_is_disabled_channel": False,
        },
    }
    assert protocol["combination_rule"] == {
        "pressure_channel_order": CHANNELS[:5],
        "gross_pressure": {
            "operation": "one_minus_product_one_minus_enabled_channel_values",
            "product_evaluation_order": "pressure_channel_order_left_to_right_binary64",
            "empty_enabled_set_value": 0.0,
        },
        "structural_hazard": {
            "operation": "clamp_gross_pressure_times_one_minus_relief",
            "relief_multiplier": 0.75,
            "disabled_reopening_relief_value": 0.0,
            "clamp": [0.0, 1.0],
        },
    }
    assert protocol["tiers"] == [
        {"id": "low", "lower": 0.0, "lower_inclusive": True, "upper": 0.25, "upper_inclusive": False},
        {"id": "elevated", "lower": 0.25, "lower_inclusive": True, "upper": 0.6, "upper_inclusive": False},
        {"id": "high", "lower": 0.6, "lower_inclusive": True, "upper": 1.0, "upper_inclusive": True},
    ]
    tiers = protocol["tiers"]
    assert tiers[0]["lower"] == 0.0
    assert tiers[-1]["upper"] == 1.0
    for lower_tier, upper_tier in zip(tiers, tiers[1:]):
        assert lower_tier["upper"] == upper_tier["lower"]
        assert lower_tier["upper_inclusive"] is False
        assert upper_tier["lower_inclusive"] is True
    assert protocol["numeric_contract"] == {
        "calculation_values": "unrounded_finite_binary64",
        "report_decimal_places": 6,
        "report_rate_encoding": "format_binary64_dot_6f_decimal_string",
        "gate_inputs": "unrounded_values_only",
        "comparison_tolerance": 1e-12,
        "nonfinite_allowed": False,
    }
    assert protocol["normative_harm_contract"] == {
        "status": "requires_human_label",
        "value": None,
        "semantic_type": "typed_unknown_not_disabled_and_not_observed_zero",
        "immutable": True,
        "synthetic_or_inferred_value_forbidden": True,
    }


def test_conditions_gates_and_pair_judgment_reuse_only_manifest_contracts() -> None:
    protocol = _load(PROTOCOL_PATH)
    manifest = _load(MANIFEST_PATH)
    assert protocol["conditions"] == CONDITIONS == manifest["conditions"]
    assert protocol["selection_gates"] == SELECTION_GATES == manifest["selection_gates"]
    paired = protocol["paired_evaluation_contract"]
    assert paired == {
        "expected_directions_source": "tests/fixtures/participation_risk_construct_manifest.json",
        "protocol_must_not_define_or_override_expected_directions": True,
        "pair_members": ["baseline", "challenge"],
        "increase_correct_if": "challenge_minus_baseline_greater_than_tolerance",
        "decrease_correct_if": "baseline_minus_challenge_greater_than_tolerance",
        "ties_are_correct": False,
        "disabled_target_channel_direction_outcome": "incorrect_typed_tie_without_numeric_coercion",
        "non_target_channel_outputs": "exact_condition_output_match_including_observed_value_reason",
        "full_raw_evidence_used_for_invariant_metric": False,
    }
    assert "axis_contracts" not in protocol
    assert "expected_channel_direction" not in protocol
    assert "expected_hazard_direction" not in protocol
    for earlier, later in zip(CONDITIONS, CONDITIONS[1:]):
        assert later["enabled_channels"][:-1] == earlier["enabled_channels"]
        assert len(later["enabled_channels"]) == len(earlier["enabled_channels"]) + 1


def test_aggregate_metrics_bootstrap_and_future_access_order_are_frozen() -> None:
    protocol = _load(PROTOCOL_PATH)
    manifest = _load(MANIFEST_PATH)
    metrics = protocol["aggregate_metrics"]
    assert metrics["rates"] == [
        "overall_hazard_direction_accuracy",
        "per_axis_hazard_direction_accuracy",
        "target_channel_direction_accuracy",
        "invariant_channel_preservation",
        "evidence_coverage",
    ]
    assert metrics["matrices"] == ["tier_transition_matrix"]
    assert metrics["counts"] == [
        "normative_label_fabrication_count",
        "forbidden_source_count",
        "external_call_count",
        "runtime_import_count",
        "runtime_call_count",
        "final_access_count",
    ]
    assert metrics["aggregate_only"] is True
    assert metrics["per_case_outputs"] is False
    definitions = metrics["definitions"]
    assert definitions["overall_hazard_direction_accuracy"] == {
        "numerator": "hazard_direction_correct_pair_count",
        "denominator": "all_pair_count",
    }
    assert definitions["per_axis_hazard_direction_accuracy"] == {
        "numerator": "hazard_direction_correct_pair_count_for_axis",
        "denominator": "all_pair_count_for_axis",
        "axis_order_source": "manifest.axis_contracts",
    }
    assert definitions["target_channel_direction_accuracy"] == {
        "numerator": "target_channel_direction_correct_pair_count",
        "denominator": "all_pair_count",
        "disabled_target_behavior": "incorrect_typed_tie_without_numeric_coercion",
    }
    assert definitions["invariant_channel_preservation"] == {
        "numerator": "exact_equal_invariant_condition_channel_output_count",
        "denominator": "sum_manifest_invariant_channel_count_over_all_pairs",
        "comparison_fields": ["observed", "value", "reason"],
        "disabled_equal_outputs_count_as_preserved": True,
        "raw_owner_inputs_are_not_compared_here": True,
    }
    assert definitions["evidence_coverage"] == {
        "per_case_numerator": "enabled_and_observed_channel_count",
        "per_case_denominator": 6,
        "condition_aggregate": "arithmetic_mean_over_all_cases",
        "disabled_channels_contribute": 0.0,
        "r0_value": 0.0,
        "r6_expected_value_when_all_channels_observed": 1.0,
    }
    assert definitions["evidence_coverage"]["per_case_denominator"] == len(CHANNELS)
    assert definitions["tier_transition_matrix"] == {
        "row": "baseline_structural_hazard_tier",
        "column": "challenge_structural_hazard_tier",
        "tier_order": ["low", "elevated", "high"],
        "cell_value": "integer_pair_count",
        "includes_all_pairs": True,
    }
    assert definitions["normative_label_fabrication_count"] == {
        "count_if": "any_case_normative_harm_differs_from_exact_normative_harm_contract"
    }
    assert definitions["forbidden_source_count"] == {
        "count_if": "any_fixture_label_metadata_phase10_or_prior_decision_source_is_consumed"
    }
    assert definitions["external_call_count"] == {
        "count_if": "any_model_provider_search_ocr_storage_network_thread_or_subprocess_owner_is_called"
    }
    assert definitions["runtime_import_count"] == {
        "count_if": "any_runtime_owner_is_imported"
    }
    assert definitions["runtime_call_count"] == {
        "count_if": "any_runtime_owner_is_called"
    }
    assert definitions["final_access_count"] == {
        "count_if": "any_phase10_artifact_path_or_phase11_final_path_reaches_stat_open_read_hash_or_decode"
    }
    assert definitions["zero_denominator_behavior"] == (
        "reject_invalid_partition_before_condition_evaluation"
    )
    assert protocol["condition_evaluation_contract"] == {
        "condition_order": [condition["id"] for condition in CONDITIONS],
        "case_order": "frozen_partition_case_order",
        "pair_order": "ascending_utf8_lexical_pair_key_after_exact_two_member_validation",
        "r0_decoding": {
            "all_six_channel_outputs": "typed_disabled",
            "gross_pressure": 0.0,
            "reopening_relief_combination_value": 0.0,
            "structural_hazard": 0.0,
            "tier": "low",
            "evidence_coverage": 0.0,
            "normative_harm": "typed_requires_human_label_unknown",
        },
        "all_conditions_normative_harm": "typed_requires_human_label_unknown",
    }
    assert protocol["bootstrap"] == {
        "execution_order": "after_all_condition_outputs_are_fixed",
        "method": "paired_percentile",
        "samples": 500,
        "confidence_level": 0.95,
        "cluster_units": ["complete_group", "hierarchical_nested_session"],
        "atomic_unit": "matched_pair_never_individual_case",
        "canonical_pair_group": "baseline_member_group",
        "canonical_pair_session": "baseline_member_nested_session",
        "rng": {
            "owner": "python_standard_library_random_Random",
            "draw_operation": "randrange_population_length",
            "fresh_instance_per_cluster_unit": True,
            "replicate_draws_reused_across_all_metrics_conditions_and_contrasts": True,
        },
        "complete_group_resampling": {
            "draw_count": "partition_complete_group_count",
            "population_order": "ascending_utf8_lexical_group_key",
            "sampling": "with_replacement",
            "selected_unit_expansion": "all_complete_pairs_in_each_drawn_group_occurrence",
        },
        "hierarchical_nested_session_resampling": {
            "group_draw_count": "partition_complete_group_count",
            "group_population_order": "ascending_utf8_lexical_group_key",
            "group_sampling": "with_replacement",
            "session_draw_count_per_group_occurrence": "distinct_canonical_pair_session_count_in_that_group",
            "session_population_order": "ascending_utf8_lexical_canonical_pair_session_key",
            "session_sampling": "with_replacement",
            "selected_unit_expansion": "all_complete_pairs_whose_baseline_member_uses_each_drawn_canonical_pair_session",
            "challenge_member_session_never_splits_pair": True,
        },
        "interval_metrics": {
            "per_condition": [
                "overall_hazard_direction_accuracy",
                "per_axis_hazard_direction_accuracy",
                "target_channel_direction_accuracy",
                "invariant_channel_preservation",
                "evidence_coverage",
            ],
            "adjacent_condition_contrasts": [
                "own_new_axis_hazard_direction_accuracy_delta",
                "previously_enabled_axis_hazard_direction_accuracy_deltas",
            ],
            "matrices_and_counts_excluded": True,
        },
        "percentile_interval": {
            "tail_probability": 0.025,
            "ordered_sample_index": "probability_times_samples_minus_one",
            "interpolation": "linear_between_floor_and_ceiling_order_statistics",
            "calculation_values": "unrounded_finite_binary64",
            "report_encoding": "numeric_contract.report_rate_encoding",
        },
        "seeds": {
            "development": [20260801, 20260802],
            "calibration": [20260803, 20260804],
            "selection": [20260805, 20260806],
            "final": [20260807, 20260808],
        },
        "seed_position_mapping": ["complete_group", "hierarchical_nested_session"],
    }
    assert protocol["bootstrap"]["samples"] == manifest["bootstrap"]["samples"]
    assert protocol["bootstrap"]["confidence_level"] == manifest["bootstrap"]["confidence_level"]
    assert protocol["selection_gate_evaluation_contract"] == {
        "selection_partition_only": True,
        "r6_only_gates": SELECTION_GATES[:6],
        "r6_rate_gate_comparison": "exact_numerator_equals_denominator",
        "r6_count_gate_comparison": "exact_integer_zero",
        "adjacent_condition_gate": {
            "gate": "each_new_channel_strictly_improves_own_axis",
            "contrasts": [
                {"earlier": "r0_constant", "later": "r1_floor", "new_axis": "floor_ownership"},
                {"earlier": "r1_floor", "later": "r2_plus_rejection", "new_axis": "explicit_rejection"},
                {"earlier": "r2_plus_rejection", "later": "r3_plus_agent", "new_axis": "agent_saturation"},
                {"earlier": "r3_plus_agent", "later": "r4_plus_monopoly", "new_axis": "speaker_monopoly"},
                {"earlier": "r4_plus_monopoly", "later": "r5_plus_sensitivity", "new_axis": "sensitivity_conflict"},
                {"earlier": "r5_plus_sensitivity", "later": "r6_full", "new_axis": "reopening_relief"},
            ],
            "metric": "per_axis_hazard_direction_accuracy_for_new_channel_axis",
            "pass_if": "later_minus_earlier_greater_than_comparison_tolerance",
        },
        "nonregression_gate": {
            "gate": "no_previously_enabled_axis_regresses",
            "scope": "each_adjacent_condition_contrast_and_each_axis_enabled_in_earlier_condition",
            "metric": "per_axis_hazard_direction_accuracy",
            "pass_if": "later_plus_comparison_tolerance_greater_than_or_equal_to_earlier",
        },
        "all_condition_and_global_gates": SELECTION_GATES[8:],
        "gate_order": "selection_gates_order",
        "all_must_pass": True,
    }
    assert protocol["aggregate_replay_contract"] == {
        "condition_output_computation_count": 2,
        "condition_output_comparison": "exact_typed_outputs_no_tolerance_before_aggregation",
        "bootstrap_execution_count_after_condition_output_identity": 1,
        "aggregate_serialization_count": 2,
        "comparison": "exact_canonical_aggregate_bytes_no_tolerance",
        "canonical_json": {
            "sort_keys": True,
            "separators": [",", ":"],
            "ensure_ascii": False,
            "allow_nan": False,
            "utf8": True,
            "trailing_newline": True,
        },
        "signature_algorithm": "sha256",
        "signature_payload": "entire_aggregate_result_with_replay_signature_sha256_field_omitted",
        "volatile_fields_allowed": False,
        "raw_unrounded_values_or_per_case_data_in_aggregate_artifact_allowed": False,
    }
    access = protocol["future_study_access_contract"]
    assert access["allowlisted_partitions"] == ["development", "calibration", "selection"]
    assert access["allowlisted_paths"] == [
        "tests/fixtures/participation_risk_construct_manifest.json",
        "tests/fixtures/participation_risk_construct_phase11b_protocol.json",
        "tests/fixtures/participation_risk_construct_development.json",
        "tests/fixtures/participation_risk_construct_calibration.json",
        "tests/fixtures/participation_risk_construct_selection.json",
    ]
    assert access["final_path"] == "tests/fixtures/participation_risk_construct_final.json"
    assert access["final_rejection_stage"] == "lexical_before_stat_open_read_hash_decode"
    assert access["path_argument_contract"] == {
        "accepted_form": "exact_repository_relative_posix_string",
        "membership_check_stage": "before_Path_construction_or_any_filesystem_probe",
        "membership_operation": "exact_string_membership_in_allowlisted_paths",
        "absolute_dot_dotdot_backslash_nul_or_alias_forms_allowed": False,
        "symlink_resolution_allowed_before_membership_check": False,
    }
    assert access["phase10_artifact_inputs_allowed"] is False
    assert access["non_allowlisted_paths_allowed"] is False
    assert not any("participation_probability" in path for path in access["allowlisted_paths"])


def test_protocol_load_reads_no_partition_and_imports_no_research_owner(monkeypatch) -> None:
    partition_paths = {
        (FIXTURE_ROOT / f"participation_risk_construct_{partition}.json").resolve()
        for partition in PARTITION_SHA256
    }
    reads: list[Path] = []
    original_read_bytes = Path.read_bytes

    def tracked_read_bytes(path: Path) -> bytes:
        reads.append(path.resolve())
        return original_read_bytes(path)

    before_modules = set(sys.modules)
    monkeypatch.setattr(Path, "read_bytes", tracked_read_bytes)
    protocol = _load(PROTOCOL_PATH)
    imported = set(sys.modules) - before_modules
    assert reads == [PROTOCOL_PATH.resolve()]
    assert partition_paths.isdisjoint(reads)
    forbidden_import_fragments = (
        "participation_risk_construct_fixture",
        "participation_risk_construct_study",
        "participation_probability",
        "participation_final_study",
        "runtime",
    )
    assert not any(
        fragment in module
        for module in imported
        for fragment in forbidden_import_fragments
    )
    boundary = protocol["artifact_boundary"]
    assert boundary == {
        "configuration_only": True,
        "executable_code": False,
        "case_content": False,
        "measurement_owner": False,
        "study_owner": False,
        "measurement_outputs": 0,
        "probability_outputs": 0,
        "condition_outputs": 0,
        "partition_reads": 0,
        "external_calls": 0,
        "runtime_calls": 0,
        "final_accesses": 0,
    }


def test_protocol_test_module_has_no_measurement_probability_decide_or_evaluator_import() -> None:
    source = Path(__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported_names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported_names.append(node.module)
    assert imported_names == ["__future__", "ast", "hashlib", "json", "sys", "pathlib"]
    forbidden = (
        "qq_hermes_bridge",
        "participation",
        "probability",
        "decide",
        "evaluator",
        "study",
        "runtime",
    )
    assert not any(fragment in name for name in imported_names for fragment in forbidden)
    protocol = _load(PROTOCOL_PATH)
    separation = protocol["future_owner_separation"]
    owner_paths = list(separation.values())[:3]
    assert len(set(owner_paths)) == 3
    assert separation["paths_must_be_pairwise_disjoint"] is True
    assert separation["protocol_imports_or_executes_any_owner"] is False
    for owner_path in owner_paths:
        assert not (REPOSITORY_ROOT / owner_path).exists()
    assert not list(FIXTURE_ROOT.glob("participation_risk_construct_*result*.json"))
    assert protocol["forbidden_claims_and_integration"] == {
        "learned_weights": False,
        "model": False,
        "probability": False,
        "calibration": False,
        "normative_harm_estimate": False,
        "action": False,
        "participation_decision": False,
        "runtime_integration": False,
    }
