from __future__ import annotations

import ast
import builtins
import hashlib
from pathlib import Path
import stat
import sys

import pytest


THIS_TEST = Path(__file__).resolve()
EXACT_TEST_PATH = "tests/test_language_mechanics_v4_fixture_artifacts.py"


def _exact_artifact_target_requested(argv: tuple[str, ...]) -> bool:
    targets: list[Path] = []
    for raw in argv[1:]:
        if raw == "--" or raw.startswith("-"):
            continue
        if "::" in raw:
            return False
        target = raw.split("::", 1)[0]
        if not target:
            return False
        targets.append(Path(target).resolve())
    return targets == [THIS_TEST]


if not _exact_artifact_target_requested(tuple(sys.argv)):
    pytest.skip("fixture_v4_artifacts:exact_allowlist_required", allow_module_level=True)


from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v4_fixture as owner


ROOT = Path(__file__).resolve().parent.parent
SOURCE_COMMIT = "85e1896b6f7639869ee1f15eb455c1e27154b586"
FIXTURE_SOURCE_FREEZE_COMMIT = "04c1ba05279816104f626438de072675e5c0d13a"
FIXTURE_SOURCE_FREEZE_GIT_BLOB = "66dfbb4ecb3dec5aebd6e856ffb8593577d358a6"
CANONICAL_OWNER_GIT_BLOB = "2daf5935879491bddf8496c8828d6d407d91517b"
PUBLISHER_IMPLEMENTATION_COMMIT = "004edf11602c03b5ab6c44d117fc4235f7465ca1"
PUBLISHER_IMPLEMENTATION_OWNER_BLOB = "04c7bd41839056fd356a3c2627af8f44c9f133f1"
PUBLISHER_IMPLEMENTATION_TEST_BLOB = "d6e1ceadeeae8a6032ca930286fb197d0f4fb073"
PUBLISHER_IMPLEMENTATION_ANCHOR = "c245ef033c9faf94b5dbe61ac1ea94527007b03a"
PARTITION_ORDER = ("development", "selection", "final")
FAMILY_ORDER = (
    "direct_factual_answer",
    "social_acknowledgement",
    "elliptical_follow_up",
    "local_correction_repair",
    "teasing_banter_response",
    "venting_acknowledgement",
    "comfort_support",
    "respectful_disagreement",
    "ambiguous_reference_clarification",
    "technical_explanation",
    "search_evidence_answer",
    "proactive_boundary",
)

FIXED_PATHS = {
    "manifest": "tests/fixtures/language_mechanics_v4_manifest.json",
    "development": "tests/fixtures/language_mechanics_v4_development.json",
    "selection": "tests/fixtures/language_mechanics_v4_selection.json",
    "final": "tests/fixtures/language_mechanics_v4_final.json",
    "receipt": "tests/fixtures/language_mechanics_v4_fixture_receipt.jsonl",
    "result": "tests/fixtures/language_mechanics_v4_fixture_result.json",
    "failure": "tests/fixtures/language_mechanics_v4_fixture_failure.json",
}
IDENTITIES = {
    "manifest": (10993, "b12c407ac47d2512e2f86ee6f73a420a2ee8575e6305792b2acc1e9ad41820b0", "1be727c00487806727c1ff198ea3e2ab4a7a033b"),
    "development": (701773, "5eb9ed619fd5e185833c6b5630b1be14f6447997c96dac5beaae0045645791b6", "369a36dd0f36bc66d674355e3e043aff4ad10bb4"),
    "selection": (702726, "04031b9fef640789f8a806414f2fa06bad87f12dd65f2c89dd6c3bb9e18ec1a6", "0c0fe7ab2129cd0511352bc7fe152d4969f0f91e"),
    "final": (703075, "573d53354571334b157fca411371092ca99ea6836e6b2595d0149551aed1d1ac", "f135e97ce4c22b2840d5ff4a0866ad60e4ffdfe1"),
    "receipt": (14216, "4a58f53f8e701dfec4a0735dd474bd3c7ba5c89e62e1c62ffed962040df3b387", "882f125b6189d313558da72cf15ee36a0db4a86b"),
    "result": (2131, "2b5b939bba5792b457ac3bb77544fb6c7bacfe7a946e732612cd4d96c5e6c18d", "1d8ce4c07a1e163e1abc7548e73d8ef04e843618"),
}
ARTIFACT_SIGNATURES = {
    "manifest": "d914d22805fa38e6b5775e22151b1f2aa1238429791b386fbe046de70036e6e6",
    "development": "eaf54c5566c202d0a9d73573e423080f7d82121d07988ff901de327ce26525ed",
    "selection": "5470544acf0535821c5cc3d0757f24e8abe022e07d72f281c01b7ed42b5232c5",
    "final": "81def82d19311b1d80d4113b56cdc01d061441acc0d88a761c2980b403343ec1",
    "result": "0f3ae170ef60f06b0115c44e88fb12aa8fcadbc0ba906da17456f29a490605a6",
}
EVENT_ORDER = (
    "attempt_started",
    "manifest_intent",
    "manifest_published",
    "development_intent",
    "development_published",
    "selection_intent",
    "selection_published",
    "final_intent",
    "final_published",
    "result_intent",
    "result_committed",
)
EVENT_ROLES = (None, "manifest", "manifest", "development", "development", "selection", "selection", "final", "final", "result", "result")
RECEIPT_LINE_SHA256 = (
    "bffa2bf9bdf1bc447506cc3a7021d9446b3b17a836337638ad3c7005057c99e6",
    "519e122258934263260c5518d2411c4d08bb61b0b894531eb955efd77fbc21d9",
    "898f15c4c406c00828c5dbfd461e5311ebc6440bbbfb18d5d9e62b2406786d7e",
    "7e2ce0c59f2bd8f2640d6229794595f42abe136bd728e89b4364a6d6e21c90e9",
    "a91eec9c72ca825358af94eaefebf29f53b0135b3c572f4c68a250fa46b2f042",
    "dab834e9256bfb1429b1a8cabab7bfba8fa664cb9c53146eb299c8860414c7b0",
    "e9cdeb244ef01ee044fb514e8228ad09e12f4023764a7ddab2899d07846c3280",
    "47851ab5be3a4983c16f395a036b7f7887052575e1f948949ec90993fb634f28",
    "75c2bdc66090d08c9cd8d8d205506fe20cf8478dcf9a0b1bccd0135e8631265e",
    "dc0d2f686d9fa07569876ca849b4704209552b3d4546bc08c75f4b1b7acf9e2c",
    "1e7a5d5c35f74d259bbe670cf330a0081d3ed624ed64b62ca4a757a21c59824e",
)
RECEIPT_SIGNATURES = (
    "d4bccdb5ee1db412a592638dafef0dad415aeafd078f027caf3fd5fe6bf19c99",
    "f50104eaffd5e018fb517d3d3b414dc40f11c60e43a79b6bffc9fc4eb96fc7f6",
    "b3b1fc9f6f71f6c6c7152a777c9cdd884d61c3da0ade37d50721b555101426f9",
    "b88b3be7dc5ff175a0912bdf1fcd4ce938d9ecedae51cd84bd26cd76f780006c",
    "7ace6dec73200abd8188b757e4d93baf9fdb8795e5b923496f3749f3cd0b899e",
    "518e96706daa5d915178c03ccd8d3ce1d020206f74862ac861b7518b93ae024d",
    "2a1be15ee5ab0293239da9295facd697d5eb45a13b3c4ef8d0e04908e9d7cc9a",
    "1e7194db9f887e6bc4b4a786e5e3c995b5bb38d97f0ceba1500189104f6a1208",
    "98818339833f8d47b78416b1d0805a8f2a5512013d6f0be4f5d0fedf04259422",
    "b2ad9d3d2ccda45325bc61269f0f20a9939ab58ae8c44580d8ad29261b6644ea",
    "bfa00129b9d8c0825481530dc9906fb94a7076dbcd2331e38f72cdaa630c6581",
)
SCHEDULES = {
    "development": {
        "concise_operation": {"compress_clause": 40, "remove_scaffold": 40, "reorder_answer_first": 40},
        "context_topology": {"direct_reply": 40, "multiparty_reference": 40, "reply_chain_repair": 40},
        "length_band": {"fragment": 40, "one_sentence": 40, "short_explanation": 40},
        "proactive_speak": 6,
        "silence": 4,
        "style_difficulty": {"easy": 40, "hard": 40, "medium": 40},
        "uncertainty_applicable": 24,
    },
    "selection": {
        "concise_operation": {"compress_clause": 32, "remove_scaffold": 48, "reorder_answer_first": 40},
        "context_topology": {"direct_reply": 32, "multiparty_reference": 40, "reply_chain_repair": 48},
        "length_band": {"fragment": 32, "one_sentence": 48, "short_explanation": 40},
        "proactive_speak": 6,
        "silence": 4,
        "style_difficulty": {"easy": 48, "hard": 32, "medium": 40},
        "uncertainty_applicable": 28,
    },
    "final": {
        "concise_operation": {"compress_clause": 48, "remove_scaffold": 32, "reorder_answer_first": 40},
        "context_topology": {"direct_reply": 48, "multiparty_reference": 40, "reply_chain_repair": 32},
        "length_band": {"fragment": 48, "one_sentence": 32, "short_explanation": 40},
        "proactive_speak": 6,
        "silence": 4,
        "style_difficulty": {"easy": 32, "hard": 48, "medium": 40},
        "uncertainty_applicable": 32,
    },
}
OWNER_ZERO_KEYS = (
    "old_fixture_imports", "old_fixture_paths", "old_fixture_reads", "old_source_bank_reads",
    "old_selection_reads", "old_final_reads", "model_calls", "runtime_calls", "search_calls",
    "ocr_calls", "onebot_qq_calls", "network_calls", "thread_calls", "process_calls",
    "subprocess_calls", "private_input_reads",
)
OWNER_FALSE_KEYS = (
    "language_mechanics_evidence", "model_generated_evidence", "human_preference_evidence",
    "real_group_evidence", "runtime_evidence", "production_improvement_evidence",
    "selection_mechanics_evidence", "final_mechanics_evidence",
)
PUBLICATION_ZERO_KEYS = (
    "model_calls", "network_calls", "ocr_calls", "onebot_qq_calls", "predecessor_final_reads",
    "predecessor_fixture_imports", "predecessor_fixture_paths", "predecessor_fixture_reads",
    "predecessor_selection_reads", "private_input_reads", "runtime_calls", "search_calls", "thread_calls",
)
PUBLICATION_FALSE_KEYS = (
    "final_authorized", "human_preference_claimed", "language_mechanics_effect_claimed",
    "model_generation_claimed", "production_effect_claimed", "runtime_effect_claimed", "selection_authorized",
)


def _path(role: str) -> Path:
    return ROOT / FIXED_PATHS[role]


def _git_blob(data: bytes) -> str:
    frame = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(frame + data, usedforsecurity=False).hexdigest()


def _canonical(role: str) -> tuple[bytes, dict[str, object]]:
    data = _path(role).read_bytes()
    payload = canonical.validate_canonical_bytes(data)
    assert type(payload) is dict
    return data, payload


def _fixed_artifacts() -> dict[str, bytes]:
    return {role: _path(role).read_bytes() for role in ("manifest", "development", "selection", "final")}


def _receipt() -> tuple[bytes, tuple[bytes, ...], tuple[dict[str, object], ...]]:
    data = _path("receipt").read_bytes()
    lines = tuple(data.splitlines(keepends=True))
    events: list[dict[str, object]] = []
    for line in lines:
        payload = canonical.validate_canonical_bytes(line)
        assert type(payload) is dict
        events.append(payload)
    return data, lines, tuple(events)


def _zero(keys: tuple[str, ...]) -> dict[str, int]:
    return {key: 0 for key in keys}


def _false(keys: tuple[str, ...]) -> dict[str, bool]:
    return {key: False for key in keys}


def _require_equal_bytes(actual: bytes, expected: bytes, code: str) -> None:
    if actual != expected:
        raise AssertionError(code)


def _require_absent(needle: bytes, haystack: bytes, code: str) -> None:
    if needle in haystack:
        raise AssertionError(code)


def test_collection_requires_the_exact_artifact_target_and_rejects_ordinary_or_mixed_roots() -> None:
    assert _exact_artifact_target_requested(("pytest", "-q", EXACT_TEST_PATH))
    assert _exact_artifact_target_requested(("pytest", str(THIS_TEST)))
    assert not _exact_artifact_target_requested(("pytest", "tests"))
    assert not _exact_artifact_target_requested(("pytest", EXACT_TEST_PATH + "::test_six_fixed_files"))
    assert not _exact_artifact_target_requested(("pytest", EXACT_TEST_PATH, "tests/test_language_mechanics_v4_fixture.py"))
    assert not _exact_artifact_target_requested(("pytest", "."))


def test_six_fixed_files_have_literal_mode_link_size_sha_and_git_blob_identities() -> None:
    for module, blob in ((canonical, CANONICAL_OWNER_GIT_BLOB), (owner, FIXTURE_SOURCE_FREEZE_GIT_BLOB)):
        source_path = Path(module.__file__)
        source_info = source_path.lstat()
        assert stat.S_ISREG(source_info.st_mode)
        assert not stat.S_ISLNK(source_info.st_mode)
        assert stat.S_IMODE(source_info.st_mode) & 0o111 == 0
        assert source_info.st_nlink == 1
        assert _git_blob(source_path.read_bytes()) == blob
    failure = _path("failure")
    assert not failure.exists()
    assert not failure.is_symlink()
    for role, (size, digest, blob) in IDENTITIES.items():
        path = _path(role)
        info = path.lstat()
        assert stat.S_ISREG(info.st_mode)
        assert not stat.S_ISLNK(info.st_mode)
        assert stat.S_IMODE(info.st_mode) == 0o644
        assert info.st_nlink == 1
        assert info.st_size == size
        data = path.read_bytes()
        assert len(data) == size
        assert hashlib.sha256(data).hexdigest() == digest
        assert _git_blob(data) == blob


def test_receipt_has_exact_source_chain_signatures_roles_order_and_terminal_result() -> None:
    data, lines, events = _receipt()
    assert len(data) == IDENTITIES["receipt"][0]
    assert len(lines) == len(events) == 11
    assert tuple(hashlib.sha256(line).hexdigest() for line in lines) == RECEIPT_LINE_SHA256
    assert tuple(event["replay_signature_sha256"] for event in events) == RECEIPT_SIGNATURES
    assert tuple(event["event"] for event in events) == EVENT_ORDER
    assert tuple(event["role"] for event in events) == EVENT_ROLES
    for sequence, event in enumerate(events):
        assert event["schema"] == "language-mechanics-v4-fixture-receipt-event-v1"
        assert event["schema_version"] == 1
        assert event["sequence"] == sequence
        assert event["source_commit"] == SOURCE_COMMIT
        assert event["fixture_source_freeze_commit"] == FIXTURE_SOURCE_FREEZE_COMMIT
        assert event["fixture_source_freeze_git_blob"] == FIXTURE_SOURCE_FREEZE_GIT_BLOB
        assert event["publisher_implementation_state"] == "publisher_implementation_frozen"
        assert event["previous_line_sha256"] == ("0" * 64 if sequence == 0 else RECEIPT_LINE_SHA256[sequence - 1])
        assert canonical.verify_domain_signature("language-mechanics-v4:fixture-receipt-event:v1", event)
        assert event["zero_counts"] == _zero(PUBLICATION_ZERO_KEYS)
        assert event["false_claims"] == _false(PUBLICATION_FALSE_KEYS)
    for index, role in ((1, "manifest"), (3, "development"), (5, "selection"), (7, "final")):
        assert events[index]["artifact_identity"] == events[index + 1]["artifact_identity"]
        assert events[index]["artifact_identity"] == {
            "bytes": IDENTITIES[role][0], "sha256": IDENTITIES[role][1], "git_blob": IDENTITIES[role][2]
        }
    assert events[9]["artifact_identity"] is None
    assert events[10]["artifact_identity"] == {
        "bytes": IDENTITIES["result"][0], "sha256": IDENTITIES["result"][1], "git_blob": IDENTITIES["result"][2]
    }


def test_result_schema_signature_source_receipt_prefix_and_actual_bytes_are_bound() -> None:
    result_data, result = _canonical("result")
    _receipt_data, receipt_lines, events = _receipt()
    assert result["schema"] == "language-mechanics-v4-fixture-result-v1"
    assert result["schema_version"] == 1
    assert result["status"] == "fixture_publication_passed"
    assert result["source_commit"] == SOURCE_COMMIT
    assert result["replay_signature_sha256"] == ARTIFACT_SIGNATURES["result"]
    assert canonical.verify_domain_signature("language-mechanics-v4:fixture-result:v1", result)
    assert result["fixture_source_freeze_commit"] == FIXTURE_SOURCE_FREEZE_COMMIT
    assert result["fixture_source_freeze_git_blob"] == FIXTURE_SOURCE_FREEZE_GIT_BLOB
    assert result["publisher_implementation_commit"] == PUBLISHER_IMPLEMENTATION_COMMIT
    assert result["publisher_implementation_owner_blob"] == PUBLISHER_IMPLEMENTATION_OWNER_BLOB
    assert result["publisher_implementation_test_blob"] == PUBLISHER_IMPLEMENTATION_TEST_BLOB
    assert result["publisher_implementation_anchor_commit"] == PUBLISHER_IMPLEMENTATION_ANCHOR
    receipt_prefix = b"".join(receipt_lines[:10])
    assert result["receipt_prefix"] == {
        "bytes": len(receipt_prefix), "events": 10, "sha256": hashlib.sha256(receipt_prefix).hexdigest()
    }
    assert result["receipt_prefix"] == {
        "bytes": 12900, "events": 10, "sha256": "9103cffde8708d6dfaff808c0901a784b2432e197638bc01a3f7e152dfe8b52a"
    }
    assert events[-1]["artifact_identity"] == {
        "bytes": len(result_data), "sha256": hashlib.sha256(result_data).hexdigest(), "git_blob": _git_blob(result_data)
    }
    assert result["artifact_order"] == ["manifest", "development", "selection", "final"]
    for role in result["artifact_order"]:
        data = _path(role).read_bytes()
        assert result["artifact_identities"][role] == {
            "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "git_blob": _git_blob(data)
        }
    assert result["zero_counts"] == _zero(PUBLICATION_ZERO_KEYS)
    assert result["false_claims"] == _false(PUBLICATION_FALSE_KEYS)


def test_manifest_and_partitions_have_exact_schemas_signatures_topology_and_schedules() -> None:
    artifacts = _fixed_artifacts()
    bundle = owner.validate_artifact_bundle(artifacts)
    manifest = bundle["manifest"]
    assert manifest["schema"] == "language-mechanics-v4-manifest-v1"
    assert manifest["schema_version"] == 1
    assert manifest["replay_signature_sha256"] == ARTIFACT_SIGNATURES["manifest"]
    assert canonical.verify_domain_signature("language-mechanics-v4:manifest:v1", manifest)
    assert manifest["partition_order"] == list(PARTITION_ORDER)
    assert manifest["condition_order"] == ["V4_00", "V4_10", "V4_01", "V4_11", "V4_X", "V4_M"]
    assert manifest["family_order"] == list(FAMILY_ORDER)
    assert manifest["authoring_seed"] == 2026072801
    assert manifest["rank_domain"] == "language-mechanics-v4|authoring-v1"
    totals = {"candidates": 0, "cases": 0, "groups": 0, "sessions": 0}
    for role in manifest["partition_order"]:
        partition = bundle["partitions"][role]
        assert partition["schema"] == "language-mechanics-v4-partition-v1"
        assert partition["schema_version"] == 1
        assert partition["partition"] == role
        assert partition["replay_signature_sha256"] == ARTIFACT_SIGNATURES[role]
        assert canonical.verify_domain_signature(f"language-mechanics-v4:partition:{role}:v1", partition)
        assert partition["topology"] == {"candidates": 720, "cases": 120, "groups": 10, "sessions": 40}
        assert partition["schedule_summary"] == SCHEDULES[role]
        assert partition["condition_order"] == manifest["condition_order"]
        assert len(partition["cases"]) == 120
        assert sum(len(case["candidates"]) for case in partition["cases"]) == 720
        record = manifest["partitions"][role]
        assert record["topology"] == partition["topology"]
        assert record["schedule_summary"] == SCHEDULES[role]
        assert record["signature"] == ARTIFACT_SIGNATURES[role]
        assert record["bytes"] == IDENTITIES[role][0]
        assert record["sha256"] == IDENTITIES[role][1]
        assert record["git_blob"] == IDENTITIES[role][2]
        for key in totals:
            totals[key] += partition["topology"][key]
    assert totals == {"candidates": 2160, "cases": 360, "groups": 30, "sessions": 120}


def test_zero_false_claims_and_construction_isolation_are_preserved() -> None:
    bundle = owner.validate_artifact_bundle(_fixed_artifacts())
    manifest = bundle["manifest"]
    assert manifest["zero_counts"] == _zero(OWNER_ZERO_KEYS)
    assert manifest["false_claims"] == _false(OWNER_FALSE_KEYS)
    assert bundle["zero_counts"] == _zero(OWNER_ZERO_KEYS)
    assert bundle["false_claims"] == _false(OWNER_FALSE_KEYS)
    witness = manifest["freshness_witness"]
    assert witness["predecessor_read_counts"] == {
        "old_fixture_imports": 0, "old_fixture_paths": 0, "old_fixture_reads": 0,
        "old_source_bank_reads": 0, "old_selection_reads": 0, "old_final_reads": 0,
    }
    assert witness["token_namespace"] == "z4"
    for role, partition in bundle["partitions"].items():
        assert partition["zero_counts"] == _zero(OWNER_ZERO_KEYS)
        assert partition["false_claims"] == _false(OWNER_FALSE_KEYS)
        assert partition["source_bank_digests"] == manifest["partitions"][role]["source_bank_digests"]
    for field in ("answers", "contexts", "echoes", "style_markers", "supports", "topics"):
        assert len({manifest["partitions"][role]["source_bank_digests"][field] for role in PARTITION_ORDER}) == 3
    for field in ("context", "profile", "semantic", "text", "token"):
        assert len({manifest["partitions"][role]["inventory_digests"][field] for role in PARTITION_ORDER}) == 3
        values = {role: set(owner._inventory_values(bundle["partitions"][role], field)) for role in PARTITION_ORDER}
        for left_index, left in enumerate(PARTITION_ORDER):
            for right in PARTITION_ORDER[left_index + 1:]:
                assert values[left].isdisjoint(values[right])


def test_pure_owner_replay_is_byte_identical_while_publisher_and_external_capabilities_are_unreachable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    publisher_module = "qq_hermes_bridge.language_mechanics_v4_fixture_publication"
    assert publisher_module not in sys.modules
    original_import = builtins.__import__
    attempted: list[str] = []
    blocked = (
        publisher_module,
        "qq_hermes_bridge.runtime",
        "qq_hermes_bridge.search",
        "qq_hermes_bridge.onebot",
        "qq_hermes_bridge.generation_service",
        "qq_hermes_bridge.model_client",
        "qq_hermes_bridge.model_output",
        "qq_hermes_bridge.model_routing",
        "qq_hermes_bridge.openai_compat",
        "socket",
        "subprocess",
        "urllib",
        "requests",
        "aiohttp",
        "httpx",
    )

    def guarded_import(name: str, *args: object, **kwargs: object) -> object:
        if name == publisher_module or any(name == prefix or name.startswith(prefix + ".") for prefix in blocked[1:]):
            attempted.append(name)
            raise AssertionError("forbidden capability import")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)
    replay = owner.render_artifacts()
    fixed = _fixed_artifacts()
    assert set(replay) == set(PARTITION_ORDER) | {"manifest"}
    for role in ("manifest", *PARTITION_ORDER):
        _require_equal_bytes(replay[role], fixed[role], "fixture_v4_artifacts:replay_bytes")
    assert owner.validate_artifact_bundle(replay)["artifact_identities"] == {
        role: {"bytes": IDENTITIES[role][0], "sha256": IDENTITIES[role][1], "git_blob": IDENTITIES[role][2]}
        for role in ("manifest", *PARTITION_ORDER)
    }
    assert attempted == []
    assert publisher_module not in sys.modules


def test_static_call_graph_has_no_publisher_runner_main_publication_or_external_capability_edge() -> None:
    test_source = Path(__file__).read_text(encoding="utf-8")
    owner_source = Path(owner.__file__).read_text(encoding="utf-8")
    owner_tree = ast.parse(owner_source)
    test_tree = ast.parse(test_source)
    fixed_callables = {"_publish_to_root", "_publish_invented", "_run_fixed_publication", "main"}
    for tree in (owner_tree, test_tree):
        called = {
            node.func.id if isinstance(node.func, ast.Name) else node.func.attr
            for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, (ast.Name, ast.Attribute))
        }
        assert fixed_callables.isdisjoint(called)
    def import_contract(tree: ast.AST) -> set[tuple[str, str, tuple[str, ...]]]:
        imports: set[tuple[str, str, tuple[str, ...]]] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.add(("import", alias.name, ()))
            elif isinstance(node, ast.ImportFrom):
                module = "." * node.level + (node.module or "")
                imports.add(("from", module, tuple(alias.name for alias in node.names)))
        return imports

    assert import_contract(owner_tree) == {
        ("from", "__future__", ("annotations",)),
        ("from", "dataclasses", ("asdict", "dataclass")),
        ("import", "hashlib", ()),
        ("import", "re", ()),
        ("from", ".", ("language_mechanics_v2_canonical",)),
    }
    assert import_contract(test_tree) == {
        ("from", "__future__", ("annotations",)),
        ("import", "ast", ()),
        ("import", "builtins", ()),
        ("import", "hashlib", ()),
        ("from", "pathlib", ("Path",)),
        ("import", "stat", ()),
        ("import", "sys", ()),
        ("import", "pytest", ()),
        (
            "from",
            "qq_hermes_bridge",
            ("language_mechanics_v2_canonical",),
        ),
        (
            "from",
            "qq_hermes_bridge",
            ("language_mechanics_v4_fixture",),
        ),
    }
    owner_calls = {
        node.func.id if isinstance(node.func, ast.Name) else node.func.attr
        for node in ast.walk(owner_tree)
        if isinstance(node, ast.Call) and isinstance(node.func, (ast.Name, ast.Attribute))
    }
    assert {
        "open", "main", "run", "Popen", "urlopen", "create_connection", "request",
        "_publish_to_root", "_publish_invented", "_run_fixed_publication",
    }.isdisjoint(owner_calls)


def test_aggregate_evidence_contains_no_case_content_tokens_urls_paths_or_claims() -> None:
    aggregate = _path("manifest").read_bytes() + _path("receipt").read_bytes() + _path("result").read_bytes()
    for forbidden in (
        b'"style_cards"', b'"turns"', b'"speaker"',
        b"z4g_", b"z4s_", b"z4c_", b"z4m_", b"z4p_", b"z4r_", b"z4u_", b"z4t_",
        b"http://", b"https://", b".env", b"/home/", b"apikey", b"api_key", b"prompt",
    ):
        _require_absent(forbidden, aggregate, "fixture_v4_artifacts:aggregate_forbidden_token")
    sensitive_keys = {
        "case_token", "group_token", "session_token", "speaker", "text", "required_addressee", "required_referent",
        "forbidden_referents", "answer_clause", "compact_answer_clause", "support_clause",
        "fact_token", "echoed_phrase", "style_card_token", "style_source_group", "addressee", "observed_markers",
        "style_axes",
    }
    values: set[str] = set()

    def collect(value: object, key: str | None = None) -> None:
        if type(value) is dict:
            for child_key, child in value.items():
                collect(child, child_key)
        elif type(value) is list:
            for child in value:
                collect(child, key)
        elif key in sensitive_keys and type(value) is str and len(value) >= 4:
            values.add(value)

    for role in PARTITION_ORDER:
        _data, partition = _canonical(role)
        collect(partition)
    for value in values:
        _require_absent(value.encode("utf-8"), aggregate, "fixture_v4_artifacts:aggregate_partition_content")
