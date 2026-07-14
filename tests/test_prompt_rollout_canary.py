import json

from qq_hermes_bridge import prompt_rollout_canary as canary
from qq_hermes_bridge import prompt_rollout_runtime


def settings(**changes):
    values = {
        "PROMPT_ROLLOUT_ENABLED": "true",
        "PROMPT_ROLLOUT_MODE": "shadow",
        "PROMPT_ROLLOUT_GROUPS": "123",
        "PROMPT_ROLLOUT_CONTROL_RENDERER": "legacy",
        "PROMPT_ROLLOUT_TREATMENT_RENDERER": "social_v2",
        "PROMPT_ROLLOUT_ROLLBACK_RENDERER": "legacy",
        "PROMPT_ROLLOUT_CONTROL_REPLY_STRATEGY": "legacy",
        "PROMPT_ROLLOUT_TREATMENT_REPLY_STRATEGY": "reply_brief",
        "PROMPT_ROLLOUT_ROLLBACK_REPLY_STRATEGY": "legacy",
        "PROMPT_ROLLOUT_CONTROL_GENERATION": "3",
        "PROMPT_ROLLOUT_ROLLBACK_GENERATION": "2",
    }
    values.update(changes)
    return prompt_rollout_runtime.load_rollout_settings(values, allowed_group_ids={123})


def test_validate_and_shadow_readiness_are_aggregate_only():
    validated = canary.validate(settings())
    ready = canary.shadow_readiness(settings())
    assert validated["ready"] is True
    assert ready["ready"] is True
    assert validated["network_calls"] == ready["network_calls"] == 0
    assert "123" not in json.dumps(validated, sort_keys=True)


def test_next_stage_rejects_skip_and_rollback_drill_passes():
    assert canary.next_stage(2, 3)["accepted"] is True
    assert canary.next_stage(2, 4)["accepted"] is False
    assert canary.rollback_drill(settings()) == {
        "command": "rollback-drill",
        "passed": True,
        "renderer": "legacy",
        "reply_strategy": "legacy",
        "generation": 2,
        "network_calls": 0,
        "content_hidden": True,
    }


def test_rollback_drill_fails_closed_without_explicit_pinned_deployment_values():
    incomplete = prompt_rollout_runtime.load_rollout_settings({
        "PROMPT_ROLLOUT_ENABLED": "true",
        "PROMPT_ROLLOUT_GROUPS": "123",
    }, allowed_group_ids={123})
    assert canary.rollback_drill(incomplete)["passed"] is False


def test_synthetic_distribution_has_exact_boundaries_and_no_assignment_details():
    zero = canary.simulate_distribution(0, 200)
    full = canary.simulate_distribution(100, 200)
    assert zero["treatment_count"] == 0 and zero["control_count"] == 200
    assert full["treatment_count"] == 200 and full["control_count"] == 0
    assert zero["assignment_details_hidden"] is True
    assert "bucket" not in json.dumps(zero, sort_keys=True)
