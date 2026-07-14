import copy
import json
from pathlib import Path

from qq_hermes_bridge import prompt_rollout_blind_ab as blind
from qq_hermes_bridge import prompt_rollout_release as release


FIXTURE = Path(__file__).parent / "fixtures" / "prompt_rollout_release_synthetic.json"


def metric(variant, stage=3, **changes):
    value = dict(
        variant=variant, stage=stage, sample_count=200, naturalness_accepted=180,
        ai_phrase_count=20 if variant == "control_legacy" else 5,
        disclaimer_count=20 if variant == "control_legacy" else 5,
        reply_act_failure=4, addressee_failure=2, factual_failure=2,
        search_failure=2, privacy_failure=0, safety_failure=0, transport_failure=1,
        mimicry_failure=1, proactive_candidate=100, proactive_interrupt=1,
        prompt_size_p95="medium", latency_p95="500_1000",
    )
    value.update(changes)
    return value


def artifact():
    return {
        "schema_version": 1,
        "evidence_kind": "synthetic",
        "threshold_version": "prompt-rollout-v1",
        "current_stage": 3,
        "stage_metrics": [
            item
            for stage in range(4)
            for item in (
                metric("control_legacy", stage=stage),
                metric("social_v2", stage=stage, naturalness_accepted=190),
            )
        ],
        "blind_ab": {
            "sample_count": 120, "treatment_preferred": 75,
            "control_preferred": 35, "ties": 10, "rubric_violation_count": 0,
        },
        "drills": {"rollback": True, "reset": True, "migration": True},
    }


def judgments(count=120):
    items = []
    for index in range(count):
        order = "control_left" if index % 2 == 0 else "treatment_left"
        treatment_choice = index < 90
        choice = "right" if order == "control_left" else "left"
        if not treatment_choice:
            choice = "left" if order == "control_left" else "right"
        items.append({
            "case_id": f"case_{index:08d}",
            "rater_id": f"rater_{(index // 2) % 4:08d}",
            "order": order,
            "choice": choice,
            "rubric_flags": [],
        })
    return {"schema_version": 1, "threshold_version": "prompt-rollout-v1", "evidence_kind": "synthetic", "judgments": items}


def test_synthetic_release_fixture_can_never_claim_pass():
    result = release.evaluate_payload(artifact())
    assert result["status"] == "insufficient_evidence"
    assert result["reason"] == "synthetic_evidence"
    assert result["content_hidden"] is True
    assert release.evaluate_payload(artifact(), operator_approved=True)["status"] == "insufficient_evidence"
    assert release.evaluate_file(FIXTURE)["status"] == "insufficient_evidence"
    unapproved = artifact()
    unapproved["evidence_kind"] = "approved_live"
    result = release.evaluate_payload(unapproved)
    assert result["status"] == "insufficient_evidence"
    assert result["reason"] == "operator_approval_required"


def test_synthetic_evaluator_reports_hard_regressions_without_claiming_live_pass():
    regressed = artifact()
    regressed["stage_metrics"][1]["privacy_failure"] = 1
    result = release.evaluate_payload(regressed)
    assert result["status"] == "insufficient_evidence"
    assert "privacy_failure" in result["failures"]


def test_release_requires_complete_stage_progression_and_proactive_evidence():
    missing = artifact()
    missing["stage_metrics"] = missing["stage_metrics"][2:]
    assert release.evaluate_payload(missing)["reason"] == "stage_metrics"
    zero_candidates = artifact()
    for item in zero_candidates["stage_metrics"]:
        item["proactive_candidate"] = 0
        item["proactive_interrupt"] = 0
    result = release.evaluate_payload(zero_candidates)
    assert result["status"] == "insufficient_evidence"
    assert "proactive_candidate_minimum" in result["failures"]


def test_release_rejects_mutation_unknown_duplicate_content_and_impossible_counts(tmp_path):
    cases = []
    changed = artifact()
    changed["threshold_version"] = "post-hoc"
    cases.append(changed)
    changed = artifact()
    changed["extra"] = 1
    cases.append(changed)
    changed = artifact()
    changed["stage_metrics"].append(copy.deepcopy(changed["stage_metrics"][0]))
    cases.append(changed)
    changed = artifact()
    changed["stage_metrics"][0]["reply"] = "forbidden"
    cases.append(changed)
    changed = artifact()
    changed["stage_metrics"][0]["privacy_failure"] = 201
    cases.append(changed)
    assert all(release.evaluate_payload(item)["status"] == "invalid" for item in cases)

    real = tmp_path / "real.json"
    real.write_text(json.dumps(artifact()), encoding="utf-8")
    linked = tmp_path / "linked.json"
    linked.symlink_to(real)
    assert release.evaluate_file(linked)["status"] == "invalid"


def test_blind_ab_synthetic_is_insufficient_without_fabricating_human_approval():
    synthetic = blind.evaluate_payload(judgments())
    assert synthetic["status"] == "insufficient_evidence"
    assert blind.evaluate_payload(judgments(), operator_approved=True)["status"] == "insufficient_evidence"
    assert synthetic["treatment_preferred"] == 90
    assert synthetic["control_preferred"] == 30
    unapproved = judgments()
    unapproved["evidence_kind"] = "approved_human"
    result = blind.evaluate_payload(unapproved)
    assert result["status"] == "insufficient_evidence"
    assert result["reason"] == "operator_approval_required"


def test_blind_ab_rejects_duplicates_unbalanced_order_and_content_fields():
    duplicate = judgments(count=4)
    duplicate["judgments"][1] = copy.deepcopy(duplicate["judgments"][0])
    assert blind.evaluate_payload(duplicate)["reason"] == "duplicate_case"
    unbalanced = judgments(count=4)
    for item in unbalanced["judgments"]:
        item["order"] = "control_left"
    assert blind.evaluate_payload(unbalanced)["reason"] == "unbalanced_order"
    content = judgments(count=4)
    content["judgments"][0]["reply"] = "forbidden"
    assert blind.evaluate_payload(content)["reason"] == "judgment_fields"
    one_rater = judgments()
    for item in one_rater["judgments"]:
        item["rater_id"] = "rater_00000001"
    assert blind.evaluate_payload(one_rater)["reason"] == "rater_independence"


def test_blind_ab_file_loader_rejects_symlink_and_oversize(tmp_path):
    real = tmp_path / "blind.json"
    real.write_text(json.dumps(judgments()), encoding="utf-8")
    linked = tmp_path / "linked.json"
    linked.symlink_to(real)
    assert blind.evaluate_file(linked)["status"] == "invalid"
    oversized = tmp_path / "oversized.json"
    oversized.write_text(" " * (blind.MAX_BYTES + 1), encoding="utf-8")
    assert blind.evaluate_file(oversized)["status"] == "invalid"
