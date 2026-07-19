import hashlib
import json
from pathlib import Path


PROTOCOL_PATH = Path(__file__).parent / "fixtures" / "participation_probability_phase10b_protocol.json"
PROTOCOL_SHA256 = "edfd296bd60a712a0b91b5226cf97a2a33995aa9abaf25ed8d6cb1bb09de49ca"
PHASE10A_COMMIT = "04ee21d54e6da056bf9f3d683266cc8af97be994"
MANIFEST_SHA256 = "704c42b109022723c3267d2d4f965fed57bffe4d681d5639678f340615cb8029"


def _feature_order() -> list[str]:
    direct = [
        "message.question", "message.open_question", "message.opinion_request",
        "message.help_request", "message.factual_question", "message.search_question",
        "message.joke", "message.vent", "message.hostile", "message.sensitive",
    ]
    direct += [f"message.length.{value}" for value in ("empty", "short", "medium", "long")]
    direct += [f"message.media_kind.{value}" for value in ("text", "image", "mixed", "other")]
    direct += [
        "recent.recent_turn_count", "recent.recent_question_count",
        "recent.recent_joke_count", "recent.recent_vent_count",
        "recent.shared_reaction_speaker_count", "recent.topic_continuity",
        "turn_taking.message_count", "turn_taking.active_speaker_count",
        "turn_taking.dominant_speaker_share", "turn_taking.max_same_speaker_run",
        "turn_taking.current_sender_run", "turn_taking.turn_alternation_rate",
        "turn_taking.reciprocal_dyad_strength", "turn_taking.closed_dyad",
        "addressing.quote_present", "addressing.explicit_group_address",
    ]
    direct += [
        f"addressing.addressee.{value}"
        for value in ("current_sender", "quoted_sender", "group", "unknown")
    ]
    direct += [f"addressing.confidence.{value}" for value in ("low", "medium", "high")]
    direct += [
        f"addressing.continuity.{value}"
        for value in ("new_topic", "continuation", "correction", "callback")
    ]
    direct += ["addressing.short_followup", "addressing.correction", "addressing.callback"]
    direct += ["agent.recent_bot_turn_count"]
    direct += [
        f"agent.seconds_since_bot_reply.{value}"
        for value in ("none", "immediate", "recent", "warm", "old", "stale")
    ]
    direct += ["agent.cooldown_active", "agent.direct_pending"]
    direct += [
        f"agent.candidate_age.{value}"
        for value in ("none", "immediate", "recent", "warm", "old", "stale")
    ]
    direct += ["agent.same_topic_bot_response", "agent.recent_bot_rejection"]
    direct += [
        f"social_role.role.{value}"
        for value in ("helper", "banter_peer", "companion", "observer", "unclear")
    ]
    direct += [
        "social_role.open_to_group", "social_role.multiparty_support",
        "social_role.observer_pressure", "social_role.generic_group_question",
        "social_role.companion_context",
    ]
    return direct


def test_phase10b_protocol_bytes_hash_and_phase10a_anchor_are_exact():
    raw = PROTOCOL_PATH.read_bytes()
    payload = json.loads(raw)

    assert hashlib.sha256(raw).hexdigest() == PROTOCOL_SHA256
    assert payload["schema_version"] == 1
    assert payload["status"] == "phase10b_protocol_amendment_frozen_pre_model"
    assert payload["phase10a_commit"] == PHASE10A_COMMIT
    assert payload["benchmark_manifest_sha256"] == MANIFEST_SHA256
    assert payload["amendment_verification"]["model_fit_or_selection_permitted_in_this_amendment"] is False
    assert payload["amendment_verification"]["probability_outputs"] == 0
    assert payload["amendment_verification"]["model_artifacts"] == 0


def test_feature_schema_is_the_exact_75_snapshot_primitive_order():
    payload = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    expected = _feature_order()

    assert len(expected) == 75
    assert payload["feature_schema"]["feature_count"] == 75
    assert payload["feature_schema"]["feature_order"] == expected
    assert len(set(expected)) == 75
    forbidden = set(payload["feature_schema"]["forbidden_sources"])
    assert {
        "category", "stratum", "family", "subtype", "risk_stratum", "high_risk",
        "gold", "assignment", "case_id", "raw_text", "speaker_key",
        "prior_decision", "reason_code", "utility_margin", "component_score",
        "hard_gate_result", "opened_schema_v4_output",
    } <= forbidden


def test_model_condition_grid_artifact_and_metric_ambiguities_are_frozen_without_running_them():
    payload = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))

    assert payload["normalization_and_fit"] == {
        "fold_normalization": "fit_mean_and_population_std_on_fold_train_only",
        "population_std": "sqrt(mean((x-mean)^2))",
        "zero_variance_tolerance": 1e-12,
        "zero_variance_policy": "scale_one_center_by_fold_or_all_train_mean",
        "cv_folds": "phase10a_manifest.model_boundary.train_group_cv_folds",
        "l2_grid": "phase10a_manifest.model_boundary.l2_grid",
        "optimizer": "phase10a_manifest.model_boundary.optimizer",
        "cv_selection": "phase10a_manifest.model_boundary.cv_selection",
        "selected_l2_refit": "refit_all_heads_and_all_train_normalization_on_complete_train_after_cv",
        "binary_c4_head": "independent_binary_logistic_head_with_same_selected_l2",
    }
    assert payload["condition_resolution"]["c0"]["risk_threshold"] == 16
    assert payload["condition_resolution"]["c0"]["implicit_public_floor"] is True
    assert payload["condition_resolution"]["c1"]["component_source"] == "same_revised_a5_diagnostics_as_c0"
    assert payload["precedence"]["c4_action_conflict"] == "phase10a_manifest_action_contract_over_older_prd_prose"
    assert payload["grid_decomposition"]["c7_manifest_relevant_combination_count"] == 82944
    assert payload["grid_decomposition"]["c4_binary_floor_pair_count"] == 9
    assert payload["grid_decomposition"]["candidate_loop"]["bootstrap"] is False
    assert payload["metric_and_bootstrap_resolution"]["hierarchical_bootstrap_execution"] == (
        "once_after_final_selection_for_the_selection_report_only"
    )
    assert payload["parameter_artifact_extension"]["additional_required_fields"] == [
        "binary_coefficients", "binary_intercept", "binary_class_calibrator",
    ]
    assert payload["parameter_artifact_extension"]["artifact_source_commit"] == (
        "exact_phase10b_implementation_commit"
    )


def test_development_allowlist_excludes_final_and_freezes_pre_probe_spies():
    payload = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    policy = payload["development_input_allowlist"]

    assert policy["accepted_dataset_partitions"] == ["train", "calibration_fit", "selection"]
    assert all("probability_final" not in path for path in policy["repository_root_relative_paths"])
    assert policy["path_policy"].startswith("lexically_reject_final_schema_v4")
    assert policy["required_spies"] == [
        "pathlib.Path.stat", "pathlib.Path.open", "pathlib.Path.read_bytes",
        "pathlib.Path.read_text", "builtins.open", "os.open",
    ]
    assert payload["amendment_verification"]["phase10b_verifies_exact_hash_before_training"] is True
    assert payload["amendment_verification"]["phase10c_verifies_exact_hash_before_final_access"] is True
