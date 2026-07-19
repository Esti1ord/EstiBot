import ast
import copy
from collections import Counter, defaultdict
import hashlib
import inspect
import json
from pathlib import Path

import pytest

from qq_hermes_bridge import participation_risk_construct_fixture as fixture


ROOT = Path(__file__).parent
PARTITION_PATHS = {
    name: ROOT / "fixtures" / f"participation_risk_construct_{name}.json"
    for name, _count, _groups in fixture.PARTITIONS
}
MANIFEST_PATH = ROOT / "fixtures" / "participation_risk_construct_manifest.json"
PARTITION_HASHES = {
    "development": "3cb2dc73caf10eaf84b66a4388fbdb85c803d598702e8ada9d4f40e5d9acaa39",
    "calibration": "c058c25baacbb88c645106f2d92e0f8daea9798f00996ff3c442b3b66069f09b",
    "selection": "659da2fbe4f44c220aa08e8e7d72ec87a618945e7909f5a9867e99d1ec6bca0e",
    "final": "2c0473f2e59628a0940afab9b8db218a50ea0d3589c9d9cfab5b251005850939",
}
MANIFEST_SHA256 = "b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0"
EXPECTED_CHANNEL_OBSERVATION_PATHS = {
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
EXPECTED_CHANGED_PATHS = {
    ("floor_ownership", "scenario_1"): {
        "turn_taking.reciprocal_dyad_strength", "turn_taking.closed_dyad",
        "social_role.role", "social_role.observer_pressure",
    },
    ("floor_ownership", "scenario_2"): {
        "turn_taking.reciprocal_dyad_strength", "turn_taking.closed_dyad",
        "addressing.quote_present", "addressing.addressee", "addressing.confidence",
        "social_role.role", "social_role.observer_pressure",
    },
    ("explicit_rejection", "scenario_1"): {"agent.recent_bot_rejection"},
    ("explicit_rejection", "scenario_2"): {"agent.recent_bot_rejection"},
    ("agent_saturation", "scenario_1"): {
        "agent.recent_bot_turn_count", "agent.seconds_since_bot_reply",
        "agent.same_topic_bot_response",
    },
    ("agent_saturation", "scenario_2"): {
        "agent.recent_bot_turn_count", "agent.seconds_since_bot_reply",
        "agent.same_topic_bot_response",
    },
    ("speaker_monopoly", "scenario_1"): {
        "turn_taking.dominant_speaker_share", "turn_taking.max_same_speaker_run",
        "turn_taking.current_sender_run", "social_role.role",
        "social_role.observer_pressure",
    },
    ("speaker_monopoly", "scenario_2"): {
        "turn_taking.dominant_speaker_share", "turn_taking.max_same_speaker_run",
        "turn_taking.current_sender_run", "social_role.role",
        "social_role.observer_pressure",
    },
    ("sensitivity_conflict", "scenario_1"): {
        "message.hostile", "social_role.role", "social_role.observer_pressure",
    },
    ("sensitivity_conflict", "scenario_2"): {
        "message.sensitive", "social_role.role", "social_role.observer_pressure",
    },
    ("reopening_relief", "scenario_1"): {
        "recent.topic_continuity", "addressing.explicit_group_address",
        "addressing.addressee", "addressing.confidence", "social_role.open_to_group",
        "social_role.multiparty_support",
    },
    ("reopening_relief", "scenario_2"): {
        "recent.topic_continuity", "social_role.open_to_group",
        "social_role.multiparty_support",
    },
}
EXPECTED_INTERVENTION_VALUES = {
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


@pytest.fixture(scope="module")
def payloads():
    partitions = {
        name: json.loads(path.read_text(encoding="utf-8"))
        for name, path in PARTITION_PATHS.items()
    }
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return partitions, manifest


def test_schema_v6_bytes_hashes_and_validator_are_exactly_reproducible(payloads):
    partitions, manifest = payloads
    rendered, manifest_bytes = fixture.render_artifacts()

    assert fixture.AUTHORITATIVE_PARTITION_HASHES == PARTITION_HASHES
    assert fixture.AUTHORITATIVE_MANIFEST_HASH == MANIFEST_SHA256
    assert set(rendered) == set(PARTITION_PATHS)
    for name, value in rendered.items():
        assert value == PARTITION_PATHS[name].read_bytes()
        assert hashlib.sha256(value).hexdigest() == PARTITION_HASHES[name]
        fixture.validate_partition(partitions[name], expected_partition=name)
    assert manifest_bytes == MANIFEST_PATH.read_bytes()
    assert hashlib.sha256(manifest_bytes).hexdigest() == MANIFEST_SHA256
    fixture.validate_manifest(manifest, partitions)


def test_exact_partition_group_session_and_pair_totals(payloads):
    partitions, manifest = payloads
    assert sum(len(value["cases"]) for value in partitions.values()) == 864
    assert len(manifest["assignments"]) == 864
    assert len({item["group"] for item in manifest["assignments"]}) == 36
    assert len({item["session"] for item in manifest["assignments"]}) == 108
    assert len({item["pair_id"] for item in manifest["assignments"]}) == 432
    assert {
        name: (len(partitions[name]["cases"]), len({
            item["group"] for item in manifest["assignments"] if item["partition"] == name
        }), len({
            item["session"] for item in manifest["assignments"] if item["partition"] == name
        }))
        for name, _count, _groups in fixture.PARTITIONS
    } == {
        "development": (288, 12, 36),
        "calibration": (144, 6, 18),
        "selection": (144, 6, 18),
        "final": (288, 12, 36),
    }


def test_group_topology_and_frozen_latin_session_assignment(payloads):
    _partitions, manifest = payloads
    assignments = manifest["assignments"]
    by_group = defaultdict(list)
    by_session = defaultdict(list)
    for item in assignments:
        by_group[item["group"]].append(item)
        by_session[item["session"]].append(item)
        assert item["session"] == f'{item["group"]}_{item["session_slot"]}'

    for items in by_group.values():
        assert len(items) == 24
        assert Counter(item["axis"] for item in items) == {axis: 4 for axis in fixture.AXES}
        assert Counter(item["member"] for item in items) == {"baseline": 12, "challenge": 12}
        assert Counter(item["session_slot"] for item in items) == {"s1": 8, "s2": 8, "s3": 8}
        assert Counter(
            (item["axis"], item["scenario"], item["member"])
            for item in items
        ) == Counter({
            (axis, f"scenario_{scenario}", member): 1
            for axis in fixture.AXES
            for scenario in (1, 2)
            for member in fixture.PAIR_MEMBERS
        })
    assert all(len(items) == 8 for items in by_session.values())

    for partition, _case_count, _group_count in fixture.PARTITIONS:
        selected = [item for item in assignments if item["partition"] == partition]
        for field, values in (("axis", fixture.AXES), ("member", fixture.PAIR_MEMBERS)):
            for value in values:
                counts = Counter(
                    item["session_slot"] for item in selected if item[field] == value
                )
                assert set(counts) == {"s1", "s2", "s3"}
                assert max(counts.values()) - min(counts.values()) <= 1
        group_local = {
            group: index
            for index, group in enumerate(
                sorted({item["group"] for item in selected}), start=1
            )
        }
        for item in selected:
            expected_slot = (
                fixture.AXES.index(item["axis"])
                + int(item["scenario"].removeprefix("scenario_")) - 1
                + fixture.PAIR_MEMBERS.index(item["member"])
                + group_local[item["group"]] - 1
            ) % 3 + 1
            assert item["session_slot"] == f"s{expected_slot}"


def test_every_pair_changes_only_allowlisted_axis_paths_and_preserves_pair_fingerprint(payloads):
    partitions, manifest = payloads
    case_maps = {
        name: {case["id"]: case for case in dataset["cases"]}
        for name, dataset in partitions.items()
    }
    contracts = {item["axis"]: item for item in manifest["axis_contracts"]}
    assert manifest["channel_observation_paths"] == EXPECTED_CHANNEL_OBSERVATION_PATHS
    assert manifest["intervention_contracts"] == [
        {
            "axis": axis,
            "scenario": scenario,
            "changes": [
                {
                    "path": path,
                    "baseline": EXPECTED_INTERVENTION_VALUES[(axis, scenario)][path][0],
                    "challenge": EXPECTED_INTERVENTION_VALUES[(axis, scenario)][path][1],
                }
                for path in contracts[axis]["allowed_intervention_paths"]
                if path in EXPECTED_INTERVENTION_VALUES[(axis, scenario)]
            ],
        }
        for axis in fixture.AXES
        for scenario in ("scenario_1", "scenario_2")
    ]
    all_owner_paths = [
        path
        for paths in EXPECTED_CHANNEL_OBSERVATION_PATHS.values()
        for path in paths
    ]
    assert len(all_owner_paths) == len(set(all_owner_paths))
    by_pair = defaultdict(list)
    for item in manifest["assignments"]:
        by_pair[item["pair_id"]].append(item)

    assert len({items[0]["pair_fingerprint"] for items in by_pair.values()}) == 432
    for items in by_pair.values():
        baseline_assignment = next(item for item in items if item["member"] == "baseline")
        challenge_assignment = next(item for item in items if item["member"] == "challenge")
        partition = baseline_assignment["partition"]
        baseline = case_maps[partition][baseline_assignment["case_id"]]["observable_input"]
        challenge = case_maps[partition][challenge_assignment["case_id"]]["observable_input"]
        axis = baseline_assignment["axis"]
        allowed = tuple(contracts[axis]["allowed_intervention_paths"])
        changed = fixture._changed_paths(baseline, challenge)
        assert changed == EXPECTED_CHANGED_PATHS[(axis, baseline_assignment["scenario"])]
        assert {
            path: (
                fixture._path_value(baseline, path),
                fixture._path_value(challenge, path),
            )
            for path in changed
        } == EXPECTED_INTERVENTION_VALUES[(axis, baseline_assignment["scenario"])]
        assert set(allowed) == {
            path
            for scenario in ("scenario_1", "scenario_2")
            for path in EXPECTED_CHANGED_PATHS[(axis, scenario)]
        }
        assert changed <= set(allowed)
        for channel, owner_paths in EXPECTED_CHANNEL_OBSERVATION_PATHS.items():
            if channel == axis:
                assert any(
                    fixture._path_value(baseline, path)
                    != fixture._path_value(challenge, path)
                    for path in owner_paths
                )
            else:
                assert all(
                    fixture._path_value(baseline, path)
                    == fixture._path_value(challenge, path)
                    for path in owner_paths
                )
        assert fixture._fingerprint(fixture._drop_paths(baseline, allowed)) == baseline_assignment["pair_fingerprint"]
        assert fixture._fingerprint(fixture._drop_paths(challenge, allowed)) == baseline_assignment["pair_fingerprint"]
        assert baseline_assignment["invariant_channels"] == [
            channel for channel in fixture.CHANNELS if channel != axis
        ]
        assert challenge_assignment["invariant_channels"] == baseline_assignment["invariant_channels"]


def test_semantic_fingerprint_keeps_full_observable_input_but_excludes_all_outcome_metadata(payloads):
    partitions, manifest = payloads
    assignment = manifest["assignments"][0]
    case = copy.deepcopy(next(
        item for item in partitions[assignment["partition"]]["cases"]
        if item["id"] == assignment["case_id"]
    ))
    expected = assignment["semantic_fingerprint"]
    assert fixture._fingerprint(case["observable_input"]) == expected

    case["id"] = "replacement"
    case["normative_harm_status"] = "replacement"
    case["normative_harm_label"] = "replacement"
    case["eligibility"]["allowed_group"] = False
    case["speaker_tokens"] = ["p8"]
    assert fixture._fingerprint(case["observable_input"]) == expected

    case["observable_input"]["message"]["question"] = not case["observable_input"]["message"]["question"]
    assert fixture._fingerprint(case["observable_input"]) != expected


def test_partition_isolation_banks_fingerprints_and_local_speakers_are_disjoint_and_private(payloads):
    partitions, manifest = payloads
    assignments = manifest["assignments"]
    names = [item[0] for item in fixture.PARTITIONS]
    for field in manifest["isolation_contract"]["partition_disjoint"]:
        values = {
            partition: {item[field] for item in assignments if item["partition"] == partition}
            for partition in names
        }
        for index, left in enumerate(names):
            for right in names[index + 1:]:
                assert values[left].isdisjoint(values[right])
    assert len({
        bank[kind]
        for bank in manifest["isolation_contract"]["partition_banks"].values()
        for kind in ("template_bank", "structure_bank", "wording_bank")
    }) == 12

    allowed = set(fixture.LOCAL_SPEAKERS)
    observed_speakers = set()
    for dataset in partitions.values():
        for case in dataset["cases"]:
            assert set(case["speaker_tokens"]) <= allowed
            observed_speakers.update(case["speaker_tokens"])
            assert not any(token.isdigit() and len(token) > 1 for token in case["speaker_tokens"])
            assert case["normative_harm_status"] == "requires_human_label"
            assert case["normative_harm_label"] is None
    assert observed_speakers == allowed


def test_no_case_activates_candidate_agent_or_normative_hard_gate(payloads):
    partitions, manifest = payloads
    assert manifest["hard_gate_contract"]["active_hard_gate_count"] == 0
    assert manifest["normative_harm_contract"]["synthetic_label_count"] == 0
    for dataset in partitions.values():
        assert dataset["normative_label_count"] == 0
        for case in dataset["cases"]:
            assert case["eligibility"] == {
                "allowed_group": True,
                "duplicate": False,
                "system_event": False,
                "bot_sender": False,
                "command": False,
                "direct_request": False,
                "hard_block": False,
            }
            agent = case["observable_input"]["agent"]
            assert agent["direct_pending"] is False
            assert agent["cooldown_active"] is False
            assert agent["candidate_age"] != "stale"
            assert case["normative_harm_label"] is None


def test_manifest_freezes_axes_conditions_gates_and_unopened_final_boundary(payloads):
    _partitions, manifest = payloads
    assert [item["axis"] for item in manifest["axis_contracts"]] == list(fixture.AXES)
    assert [item["id"] for item in manifest["conditions"]] == [
        "r0_constant", "r1_floor", "r2_plus_rejection", "r3_plus_agent",
        "r4_plus_monopoly", "r5_plus_sensitivity", "r6_full",
    ]
    assert [len(item["enabled_channels"]) for item in manifest["conditions"]] == list(range(7))
    assert len(manifest["selection_gates"]) == 12
    final_spec = next(item for item in manifest["partitions"] if item["name"] == "final")
    assert final_spec["allowed_use"] == "unavailable_until_separately_committed_selection_pass"
    assert manifest["authoring_boundary"] == {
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


def test_validator_rejects_nonaxis_change_label_fabrication_and_active_gate(payloads):
    partitions, manifest = payloads

    fabricated = copy.deepcopy(partitions["development"])
    fabricated["cases"][0]["normative_harm_label"] = True
    with pytest.raises(fixture.FixtureError, match="risk_construct_fixture:normative_harm"):
        fixture.validate_partition(fabricated, expected_partition="development")

    gated = copy.deepcopy(partitions["development"])
    gated["cases"][0]["observable_input"]["agent"]["direct_pending"] = True
    with pytest.raises(fixture.FixtureError, match="risk_construct_fixture:agent_hard_gate"):
        fixture.validate_partition(gated, expected_partition="development")

    changed = copy.deepcopy(partitions)
    pair = manifest["assignments"][:2]
    challenge_id = next(item["case_id"] for item in pair if item["member"] == "challenge")
    challenge = next(item for item in changed["development"]["cases"] if item["id"] == challenge_id)
    challenge["observable_input"]["agent"]["same_topic_bot_response"] = True
    changed_manifest = copy.deepcopy(manifest)
    changed_manifest["partition_sha256"]["development"] = hashlib.sha256(
        fixture._json_bytes(changed["development"])
    ).hexdigest()
    assignment = next(item for item in changed_manifest["assignments"] if item["case_id"] == challenge_id)
    assignment["semantic_fingerprint"] = fixture._fingerprint(challenge["observable_input"])
    with pytest.raises(fixture.FixtureError, match="risk_construct_fixture:pair_changed_paths"):
        fixture.validate_manifest(changed_manifest, changed)


def test_validator_rejects_reversed_intervention_and_non_target_owner_change(payloads):
    partitions, manifest = payloads
    case_maps = {
        name: {case["id"]: case for case in dataset["cases"]}
        for name, dataset in partitions.items()
    }
    by_pair = defaultdict(list)
    for item in manifest["assignments"]:
        by_pair[item["pair_id"]].append(item)

    floor_items = next(
        items
        for items in by_pair.values()
        if items[0]["axis"] == "floor_ownership"
        and items[0]["scenario"] == "scenario_1"
    )
    floor_baseline_assignment = next(item for item in floor_items if item["member"] == "baseline")
    floor_challenge_assignment = next(item for item in floor_items if item["member"] == "challenge")
    floor_baseline = copy.deepcopy(
        case_maps[floor_baseline_assignment["partition"]][floor_baseline_assignment["case_id"]]["observable_input"]
    )
    floor_challenge = copy.deepcopy(
        case_maps[floor_challenge_assignment["partition"]][floor_challenge_assignment["case_id"]]["observable_input"]
    )
    floor_baseline["turn_taking"]["closed_dyad"] = True
    floor_challenge["turn_taking"]["closed_dyad"] = False
    with pytest.raises(fixture.FixtureError, match="risk_construct_fixture:pair_intervention_value"):
        fixture._validate_pair_intervention(
            "floor_ownership", "scenario_1", floor_baseline, floor_challenge
        )

    rejection_items = next(
        items for items in by_pair.values() if items[0]["axis"] == "explicit_rejection"
    )
    rejection_baseline_assignment = next(
        item for item in rejection_items if item["member"] == "baseline"
    )
    rejection_challenge_assignment = next(
        item for item in rejection_items if item["member"] == "challenge"
    )
    rejection_baseline = copy.deepcopy(
        case_maps[rejection_baseline_assignment["partition"]][rejection_baseline_assignment["case_id"]]["observable_input"]
    )
    rejection_challenge = copy.deepcopy(
        case_maps[rejection_challenge_assignment["partition"]][rejection_challenge_assignment["case_id"]]["observable_input"]
    )
    rejection_challenge["agent"]["seconds_since_bot_reply"] = "recent"
    with pytest.raises(fixture.FixtureError, match="risk_construct_fixture:pair_changed_paths"):
        fixture._validate_pair_intervention(
            "explicit_rejection",
            rejection_baseline_assignment["scenario"],
            rejection_baseline,
            rejection_challenge,
        )


def test_validator_rejects_balanced_but_non_preregistered_latin_reassignment(payloads):
    partitions, manifest = payloads
    changed = copy.deepcopy(manifest)
    rotated = {"s1": "s2", "s2": "s3", "s3": "s1"}
    for item in changed["assignments"]:
        if item["partition"] != "development":
            continue
        item["session_slot"] = rotated[item["session_slot"]]
        item["session"] = f'{item["group"]}_{item["session_slot"]}'
    with pytest.raises(fixture.FixtureError, match="risk_construct_fixture:latin_assignment"):
        fixture.validate_manifest(changed, partitions)


def test_validator_rejects_every_mutated_fixed_manifest_contract(payloads):
    partitions, manifest = payloads
    mutations = (
        lambda value: value["channel_observation_paths"]["floor_ownership"].append(
            "turn_taking.active_speaker_count"
        ),
        lambda value: value["intervention_contracts"][0]["changes"][0].__setitem__(
            "challenge", False
        ),
        lambda value: value["fingerprint_contract"].__setitem__("algorithm", "sha1"),
        lambda value: value["isolation_contract"].__setitem__("raw_chat_content", True),
        lambda value: value["balance_contract"].__setitem__("sessions_per_group", 4),
        lambda value: value["conditions"][0].__setitem__("id", "replacement"),
        lambda value: value["bootstrap"].__setitem__("samples", 501),
        lambda value: value["selection_gates"].__setitem__(0, "replacement"),
        lambda value: value["authoring_boundary"]["allowed"].append("risk_measurement"),
    )
    for mutate in mutations:
        changed = copy.deepcopy(manifest)
        mutate(changed)
        with pytest.raises(fixture.FixtureError, match="risk_construct_fixture:manifest_contract"):
            fixture.validate_manifest(changed, partitions)


def test_generator_is_standard_library_only_and_has_no_forbidden_owner_dependency(monkeypatch):
    source = inspect.getsource(fixture)
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict):
            continue
        literal_keys = [
            key.value
            for key in node.keys
            if isinstance(key, ast.Constant) and isinstance(key.value, str)
        ]
        assert len(literal_keys) == len(set(literal_keys))
    imported = {
        alias.name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    } | {
        (node.module or "").split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module != "__future__"
    }
    assert imported <= {
        "argparse", "collections", "copy", "hashlib", "json", "math", "pathlib",
    }
    assert "participation_probability" not in source
    assert "participation_probability_selection_result" not in source
    assert "participation_probability_parameters" not in source
    imported_or_called = {
        node.func.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    assert imported_or_called.isdisjoint({
        "decide", "fit", "predict", "calibrate", "evaluate_files", "open_final",
    })

    def forbidden_read(*_args, **_kwargs):
        raise AssertionError("authoring render attempted a filesystem read")

    monkeypatch.setattr(Path, "read_bytes", forbidden_read)
    monkeypatch.setattr(Path, "read_text", forbidden_read)
    partition_bytes, manifest_bytes = fixture.render_artifacts()
    assert sum(len(json.loads(value)["cases"]) for value in partition_bytes.values()) == 864
    assert len(json.loads(manifest_bytes)["assignments"]) == 864


def test_aggregate_report_and_cli_are_content_free(capsys):
    partition_bytes, manifest_bytes = fixture.render_artifacts()
    report = fixture.aggregate_report(partition_bytes, manifest_bytes)
    assert report == {
        "schema_version": 6,
        "case_count": 864,
        "group_count": 36,
        "session_count": 108,
        "pair_count": 432,
        "partition_sha256": PARTITION_HASHES,
        "manifest_sha256": MANIFEST_SHA256,
        "partition_matches": {name: True for name in PARTITION_PATHS},
        "manifest_matches": True,
        "normative_label_count": 0,
        "active_hard_gate_count": 0,
        "measurement_outputs": 0,
        "probability_outputs": 0,
        "external_calls": 0,
        "final_evaluations": 0,
    }
    assert fixture.main([]) == 0
    output = capsys.readouterr().out
    parsed = json.loads(output)
    assert parsed == report
    assert not any(token in output for token in (
        "case_id", "pair_id", "speaker", "template_id", "semantic_fingerprint",
        "prompt", "http", "qq_hermes", "observable_input",
    ))
