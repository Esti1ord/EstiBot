"""Offline-only prompt rollout validation and drill commands."""
from __future__ import annotations

import argparse
from dataclasses import replace
import json
import os
from typing import Any

from . import prompt_rollout
from . import prompt_rollout_release
from . import prompt_rollout_runtime


_SYNTHETIC_SECRET = b"qq-hermes-offline-rollout-simulation"


def _settings_from_environment() -> prompt_rollout_runtime.RuntimeRolloutSettings:
    allowed = _allowed_groups_from_environment()
    return prompt_rollout_runtime.load_rollout_settings({
        key: os.environ[key]
        for key in prompt_rollout_runtime.ROLLOUT_ENV_KEYS
        if key in os.environ
    }, allowed_group_ids=allowed)


def _allowed_groups_from_environment() -> frozenset[int]:
    raw = os.environ.get("GROUP_IDS", os.environ.get("ALLOWED_GROUP_IDS", ""))
    values = {part.strip() for part in raw.replace("，", ",").split(",") if part.strip()}
    target = os.environ.get("TARGET_GROUP_ID", "").strip()
    if target:
        values.add(target)
    if any(not value.isascii() or not value.isdigit() or value.startswith("0") or len(value) > 32 for value in values):
        return frozenset()
    return frozenset(int(value) for value in values)


def validate(settings: prompt_rollout_runtime.RuntimeRolloutSettings) -> dict[str, Any]:
    policy = settings.policy
    ready = bool(policy.valid and (not policy.enabled or settings.enrolled_groups))
    return {
        "command": "validate",
        "valid": policy.valid,
        "enabled": policy.enabled,
        "mode": policy.mode.value,
        "enrolled_count": len(settings.enrolled_groups),
        "stage_override_count": len(settings.group_stages),
        "ready": ready,
        "content_hidden": True,
        "identifiers_hidden": True,
        "secret_hidden": True,
        "network_calls": 0,
    }


def shadow_readiness(settings: prompt_rollout_runtime.RuntimeRolloutSettings) -> dict[str, Any]:
    policy = settings.policy
    ready = bool(
        policy.valid and policy.enabled and policy.mode is prompt_rollout.RolloutMode.SHADOW
        and settings.enrolled_groups and settings.control_configured
        and policy.control_renderer is not policy.treatment_renderer
    )
    return {
        "command": "shadow-readiness",
        "ready": ready,
        "enrolled_count": len(settings.enrolled_groups),
        "control_renderer": policy.control_renderer.value,
        "treatment_renderer": policy.treatment_renderer.value,
        "content_hidden": True,
        "network_calls": 0,
    }


def next_stage(current: int, requested: int) -> dict[str, Any]:
    try:
        current_stage = prompt_rollout.FeatureStage(current)
        requested_stage = prompt_rollout.FeatureStage(requested)
    except (TypeError, ValueError):
        transition = None
    else:
        transition = prompt_rollout.transition_stage(current_stage, requested_stage)
    return {
        "command": "next-stage",
        "accepted": transition is not None,
        "current": current if type(current) is int and 0 <= current <= 4 else -1,
        "requested": requested if type(requested) is int and 0 <= requested <= 4 else -1,
        "network_calls": 0,
    }


def simulate_distribution(percent: int, samples: int, generation: int = 1) -> dict[str, Any]:
    if type(percent) is not int or not 0 <= percent <= 100 or type(samples) is not int or not 1 <= samples <= 100_000:
        return {"command": "simulate", "valid": False, "network_calls": 0}
    treatment = 0
    for index in range(samples):
        assignment = prompt_rollout.sticky_assignment(
            secret=_SYNTHETIC_SECRET,
            generation=generation,
            percent=percent,
            scope=prompt_rollout.AssignmentScope.GROUP,
            group_key=f"synthetic_{index}",
        )
        treatment += int(assignment is not None and assignment.variant is prompt_rollout.RolloutVariant.TREATMENT)
    return {
        "command": "simulate",
        "valid": True,
        "sample_count": samples,
        "treatment_count": treatment,
        "control_count": samples - treatment,
        "assignment_details_hidden": True,
        "network_calls": 0,
    }


def rollback_drill(settings: prompt_rollout_runtime.RuntimeRolloutSettings) -> dict[str, Any]:
    policy = settings.policy
    configured = bool(
        policy.valid
        and settings.rollback_configured
        and settings.enrolled_groups
        and policy.rollback_reply_strategy is prompt_rollout.RolloutReplyStrategy.LEGACY
    )
    config = replace(policy, enabled=True, mode=prompt_rollout.RolloutMode.ROLLBACK, valid=configured)
    plan = prompt_rollout.resolve_rollout(
        config,
        enrolled=True,
        route=prompt_rollout.RolloutRoute.DIRECT,
    )
    passed = bool(
        plan.reason is prompt_rollout.RolloutReason.ROLLBACK
        and plan.live_renderer is policy.rollback_renderer
        and plan.live_reply_strategy is policy.rollback_reply_strategy
        and plan.config_generation == policy.rollback_generation
        and plan.features == prompt_rollout.FeatureFlags()
    )
    return {
        "command": "rollback-drill",
        "passed": passed,
        "renderer": plan.live_renderer.value,
        "reply_strategy": plan.live_reply_strategy.value,
        "generation": plan.config_generation,
        "network_calls": 0,
        "content_hidden": True,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline prompt rollout operations.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate")
    sub.add_parser("shadow-readiness")
    stage = sub.add_parser("next-stage")
    stage.add_argument("current", type=int)
    stage.add_argument("requested", type=int)
    simulation = sub.add_parser("simulate")
    simulation.add_argument("percent", type=int)
    simulation.add_argument("samples", type=int)
    simulation.add_argument("--generation", type=int, default=1)
    gate = sub.add_parser("release-gate")
    gate.add_argument("artifact")
    gate.add_argument("--approve-live", action="store_true")
    sub.add_parser("rollback-drill")
    args = parser.parse_args(argv)
    if args.command == "validate":
        result = validate(_settings_from_environment())
        success = result["valid"]
    elif args.command == "shadow-readiness":
        result = shadow_readiness(_settings_from_environment())
        success = result["ready"]
    elif args.command == "next-stage":
        result = next_stage(args.current, args.requested)
        success = result["accepted"]
    elif args.command == "simulate":
        result = simulate_distribution(args.percent, args.samples, args.generation)
        success = result["valid"]
    elif args.command == "release-gate":
        result = prompt_rollout_release.evaluate_file(
            args.artifact,
            operator_approved=args.approve_live,
        )
        result["command"] = "release-gate"
        result["network_calls"] = 0
        success = result["status"] == "pass"
    else:
        result = rollback_drill(_settings_from_environment())
        success = result["passed"]
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
