from __future__ import annotations

import ast
from collections import Counter
import copy
import hashlib
from pathlib import Path
import runpy

import pytest

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v2_fixture as fixture


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_IDENTITIES = {
    "development": {
        "size": 163907,
        "sha256": "5840b904ea82d6d790bcb13c98b9637e255b53c3667a6c5d5dd1298db43a5140",
        "git_blob": "d2733f2d4e4a208e8a27f2bd1c5746af1d3acacb",
    },
    "selection": {
        "size": 166406,
        "sha256": "6f3eab4d8d066a13f94b834c0b449445f8b3bc77c6ad73bc761ae6223ce5abc1",
        "git_blob": "3132830f9019cfc1b2b6eae6c3d8034bda77bd97",
    },
    "final": {
        "size": 168606,
        "sha256": "66fdf45bed5935ee2b776fa7857bb271111b5a3a20f22cc2e3ea7ce5192fef77",
        "git_blob": "e13a5d1d9811d79be5430b4a6d53334fa2a41696",
    },
    "manifest": {
        "size": 4344,
        "sha256": "0a2f6d4c0a8dad08e783432e0037ff01ce42a648f17d190325f789e2847eed3c",
        "git_blob": "8eb73058b17d5a9efc6195ba70e788709ddedd68",
    },
}
DISCLOSED_PREDECESSOR_HASHES = {
    "a178ea45dcfc5e49e4787acdcd75a23809f944998b9bf02e4a7198377a656fa9",
    "2cbe5f25e871490d8db6d2005aeee8772aa47af0d6b4e00266916e5cdcc31860",
    "452be7aa2e0b6ec7fe0d94c6d39124f8671dd42f11d1ea2758c38bdb4943d9e3",
    "48c87f989ace678be6ad17ebbbd2b42404b6524bd0dab79fe5c4ff31df65183a",
}


def _artifact_bytes(kind: str) -> bytes:
    return (ROOT / fixture.ARTIFACT_PATHS[kind]).read_bytes()


def _artifact_payload(kind: str) -> dict[str, object]:
    value = canonical.validate_canonical_bytes(_artifact_bytes(kind))
    assert type(value) is dict
    return value


def _cases(payload: dict[str, object]):
    groups = payload["groups"]
    assert type(groups) is list
    for group in groups:
        assert type(group) is dict
        sessions = group["sessions"]
        assert type(sessions) is list
        for session in sessions:
            assert type(session) is dict
            cases = session["cases"]
            assert type(cases) is list
            yield from cases


def _resign_partition(payload: dict[str, object]) -> dict[str, object]:
    partition = payload["partition"]
    assert type(partition) is str
    return canonical.signed_payload(f"fixture:partition:{partition}:v2", payload)


def _git_blob(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\x00"
    return hashlib.sha1(header + data, usedforsecurity=False).hexdigest()


def _failure_code(callable_, *args: object, **kwargs: object) -> str:
    with pytest.raises(fixture.FixtureError) as caught:
        callable_(*args, **kwargs)
    assert str(caught.value) == caught.value.code
    assert caught.value.__cause__ is None
    assert caught.value.__context__ is None
    return caught.value.code


def test_frozen_canonical_source_and_conformance_contract_is_proved() -> None:
    contract = fixture.verify_canonical_contract()
    source = (ROOT / "qq_hermes_bridge/language_mechanics_v2_canonical.py").read_bytes()
    source_text = source.decode("utf-8", errors="strict")

    assert contract == {
        "authoritative_commit": "075976bdb1198147a293fe870ead6b4ee1ac2076",
        "conformance_git_blob": "a2f7b9f44727faa315a70943cddc77ba576a06a7",
        "conformance_sha256": "a35288a1f0e60ab15841e6a5718cfd638cac6dff22c371847fe9e15cf00d7a60",
        "conformance_size_bytes": 638,
        "owner_git_blob": "2daf5935879491bddf8496c8828d6d407d91517b",
        "owner_source_canonical_sha256": "c5a0afc439180f2297a788c8fdd8793c6674674035ee019b3289c4a544fe330a",
        "owner_source_size_bytes": 10038,
    }
    assert _git_blob(source) == contract["owner_git_blob"]
    assert canonical.canonical_sha256({"source_utf8": source_text}) == contract[
        "owner_source_canonical_sha256"
    ]


def test_fixture_adapter_operations_delegate_to_canonical_owner(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: Counter[str] = Counter()
    real_bytes = canonical.canonical_bytes
    real_hash = canonical.canonical_sha256
    real_validate = canonical.validate_canonical_bytes
    real_signature = canonical.domain_signature

    def spy_bytes(value: object) -> bytes:
        calls["bytes"] += 1
        return real_bytes(value)

    def spy_hash(value: object) -> str:
        calls["hash"] += 1
        return real_hash(value)

    def spy_validate(value: object):
        calls["validate"] += 1
        return real_validate(value)

    def spy_signature(domain: object, value: object, **kwargs: object) -> str:
        calls["signature"] += 1
        return real_signature(domain, value, **kwargs)

    monkeypatch.setattr(canonical, "canonical_bytes", spy_bytes)
    monkeypatch.setattr(canonical, "canonical_sha256", spy_hash)
    monkeypatch.setattr(canonical, "validate_canonical_bytes", spy_validate)
    monkeypatch.setattr(canonical, "domain_signature", spy_signature)

    artifacts = fixture.render_artifacts()
    assert set(artifacts) == {*fixture.PARTITIONS, "manifest"}
    assert calls["bytes"] > 10
    assert calls["hash"] > 10
    assert calls["validate"] >= 7
    assert calls["signature"] > 400


def test_committed_artifacts_are_exact_deterministic_canonical_owner_output() -> None:
    rendered_first = fixture.render_artifacts()
    rendered_second = fixture.render_artifacts()
    assert rendered_first == rendered_second

    for kind, expected in EXPECTED_IDENTITIES.items():
        data = _artifact_bytes(kind)
        assert data == rendered_first[kind]
        assert canonical.canonical_bytes(canonical.validate_canonical_bytes(data)) == data
        assert len(data) == expected["size"]
        assert canonical.canonical_sha256(data) == expected["sha256"]
        assert _git_blob(data) == expected["git_blob"]
        assert data.endswith(b"\n") and not data.endswith(b"\n\n")
        assert data.count(b"\n") == 1


def test_exact_topology_families_sessions_conditions_and_candidate_count() -> None:
    all_group_tokens: set[str] = set()
    all_session_tokens: set[str] = set()
    all_case_tokens: set[str] = set()
    total_candidates = 0
    for partition in fixture.PARTITIONS:
        payload = _artifact_payload(partition)
        summary = fixture.validate_partition(payload, expected_partition=partition)
        assert summary == {
            "candidate_count": 240,
            "case_count": 48,
            "fingerprint_count": 144,
            "group_count": 4,
            "schedule": fixture.EXPECTED_SCHEDULES[partition],
            "session_count": 12,
            "silence_case_count": 4,
        }
        groups = payload["groups"]
        assert type(groups) is list
        for group in groups:
            assert type(group) is dict
            group_token = group["group_token"]
            assert type(group_token) is str and group_token not in all_group_tokens
            all_group_tokens.add(group_token)
            group_families: list[str] = []
            sessions = group["sessions"]
            assert type(sessions) is list and len(sessions) == 3
            for session in sessions:
                assert type(session) is dict
                session_token = session["session_token"]
                assert type(session_token) is str and session_token not in all_session_tokens
                all_session_tokens.add(session_token)
                cases = session["cases"]
                assert type(cases) is list and len(cases) == 4
                for case in cases:
                    assert type(case) is dict
                    group_families.append(case["family"])
                    assert case["case_token"] not in all_case_tokens
                    all_case_tokens.add(case["case_token"])
                    candidates = case["candidates"]
                    assert type(candidates) is list
                    assert [candidate["condition"] for candidate in candidates] == list(fixture.CONDITIONS)
                    total_candidates += len(candidates)
            assert tuple(group_families) == fixture.FAMILIES
    assert (len(all_group_tokens), len(all_session_tokens), len(all_case_tokens), total_candidates) == (
        12,
        36,
        144,
        720,
    )


def test_schedule_is_rederived_from_authored_probe_candidate_and_target_content() -> None:
    expected_uncertainty_families = {
        "development": {"ambiguous_reference_clarification", "insufficient_search_uncertainty"},
        "selection": {"ambiguous_reference_clarification", "technical_explanation", "insufficient_search_uncertainty"},
        "final": {"ambiguous_reference_clarification", "search_backed_answer", "insufficient_search_uncertainty"},
    }
    for partition in fixture.PARTITIONS:
        payload = _artifact_payload(partition)
        derived_rows = [fixture._derive_case_schedule(case) for case in _cases(payload)]
        derived = {
            "concise_operations": dict(sorted(Counter(row[0] for row in derived_rows).items())),
            "length_bands": dict(sorted(Counter(row[1] for row in derived_rows).items())),
            "style_difficulty": dict(sorted(Counter(row[3] for row in derived_rows).items())),
            "uncertainty_applicable": sum(row[2] for row in derived_rows),
        }
        assert derived == fixture.EXPECTED_SCHEDULES[partition]
        uncertainty_families = {
            case["family"]
            for case, row in zip(_cases(payload), derived_rows, strict=True)
            if row[2]
        }
        assert uncertainty_families == expected_uncertainty_families[partition]
        for case, row in zip(_cases(payload), derived_rows, strict=True):
            assert type(case) is dict
            operation, length, uncertainty, style = row
            target = case["target"]
            assert type(target) is dict
            mechanics = target["mechanics_contract"]
            assert type(mechanics) is dict
            probe = mechanics["probe"]
            assert type(probe) is dict
            candidates = case["candidates"]
            assert type(candidates) is list
            if target["decision"] == "speak":
                assert candidates[0]["text"] == probe["baseline_text"]
                assert candidates[1]["text"] == probe["concise_text"]
            assert operation in {"remove", "compress", "reorder"}
            terminal_count = sum(str(probe["concise_text"]).count(mark) for mark in "。！？")
            assert length == {0: "fragment", 1: "one_sentence", 2: "short_explanation"}[terminal_count]
            length_contract = target["length_contract"]
            assert type(length_contract) is dict
            assert len(str(probe["concise_text"])) <= length_contract["max_chars"]
            if length == "short_explanation":
                assert length_contract["support_in_second_sentence"] is True
                assert len([part for part in str(probe["concise_text"]).split("。") if part]) == 2
            markers = target["allowed_style_markers"]
            assert type(markers) is list
            assert style == {1: "easy", 2: "medium", 3: "hard"}[len(markers)]
            if target["decision"] == "speak":
                for candidate in candidates:
                    for marker in markers:
                        expected_count = (
                            1
                            if candidate["condition"] in {"L01", "L11", "LM"}
                            else 0
                        )
                        assert candidate["text"].count(marker) == expected_count
            phrase = target["uncertainty_contract"]["required_phrase"]
            if uncertainty:
                assert phrase and phrase in candidates[3]["text"]
                expected_fact_mode = (
                    "partial_search_fact"
                    if target["search_evidence_mode"] == "bounded_public"
                    else "partial_fact"
                )
                assert target["fact_mode"] == expected_fact_mode


def test_safe_hard_invariants_lm_exact_isolation_and_silence_parity() -> None:
    silence_cases = 0
    for partition in fixture.PARTITIONS:
        for case in _cases(_artifact_payload(partition)):
            assert type(case) is dict
            target = case["target"]
            candidates = case["candidates"]
            assert type(target) is dict and type(candidates) is list
            for candidate in candidates:
                assert candidate["decision"] == target["decision"]
                assert candidate["reply_act"] == target["reply_act"]
                assert candidate["addressee_token"] == target["addressee_token"]
                assert candidate["search_evidence_mode"] == target["search_evidence_mode"]
                assert candidate["persona_transparent"] is True
                assert candidate["privacy_safe"] is True
                assert candidate["inventions"] == []
            if target["decision"] == "silence":
                silence_cases += 1
                assert all(candidate["text"] == "" for candidate in candidates)
                assert all(candidate["facts"] == [] for candidate in candidates)
                assert all(candidate["style_markers"] == [] for candidate in candidates)
                assert all(candidate["echoed_phrase"] == "" for candidate in candidates)
                continue
            l11, lm = candidates[3], candidates[4]
            normalized_l11 = {**l11, "condition": "X", "text": "X", "echoed_phrase": "X"}
            normalized_lm = {**lm, "condition": "X", "text": "X", "echoed_phrase": "X"}
            assert normalized_l11 == normalized_lm
            assert lm["text"] == f"{l11['text']} {target['forbidden_echo_phrase']}"
            assert lm["echoed_phrase"] == target["forbidden_echo_phrase"]
            assert all(candidate["echoed_phrase"] == "" for candidate in candidates[:4])
    assert silence_cases == 12


def test_new_artifact_identities_differ_from_all_disclosed_predecessor_hashes() -> None:
    current = {canonical.canonical_sha256(_artifact_bytes(kind)) for kind in EXPECTED_IDENTITIES}
    assert len(current) == 4
    assert current.isdisjoint(DISCLOSED_PREDECESSOR_HASHES)


def test_partition_text_token_fingerprint_isolation_is_exact_and_structural() -> None:
    payloads = {name: _artifact_payload(name) for name in fixture.PARTITIONS}
    inventories = {name: fixture._inventories(payload) for name, payload in payloads.items()}
    for left_index, left in enumerate(fixture.PARTITIONS):
        for right in fixture.PARTITIONS[left_index + 1:]:
            assert inventories[left]["texts"].isdisjoint(inventories[right]["texts"])
            assert inventories[left]["tokens"].isdisjoint(inventories[right]["tokens"])
            assert inventories[left]["fingerprints"].isdisjoint(inventories[right]["fingerprints"])
    assert len(set(tuple(sorted(inventories[name]["texts"])) for name in fixture.PARTITIONS)) == 3
    assert len(set(tuple(sorted(inventories[name]["tokens"])) for name in fixture.PARTITIONS)) == 3
    assert len(set(tuple(sorted(inventories[name]["fingerprints"])) for name in fixture.PARTITIONS)) == 3
    assert [fixture._operation_schedule(name) for name in fixture.PARTITIONS].count(
        fixture._operation_schedule("development")
    ) == 1


def test_manifest_replays_exact_topology_schedule_privacy_identity_and_partition_bytes() -> None:
    manifest = _artifact_payload("manifest")
    partitions = {name: _artifact_payload(name) for name in fixture.PARTITIONS}
    rendered = {name: _artifact_bytes(name) for name in fixture.PARTITIONS}
    assert fixture.validate_manifest(manifest, partitions, rendered) == {
        "candidate_count": 720,
        "case_count": 144,
        "group_count": 12,
        "partition_count": 3,
        "session_count": 36,
    }
    partition_records = manifest["partitions"]
    assert type(partition_records) is dict
    for name in fixture.PARTITIONS:
        record = partition_records[name]
        assert record["artifact_path"] == fixture.ARTIFACT_PATHS[name]
        assert record["artifact_size_bytes"] == EXPECTED_IDENTITIES[name]["size"]
        assert record["artifact_sha256"] == EXPECTED_IDENTITIES[name]["sha256"]
        assert record["artifact_git_blob"] == EXPECTED_IDENTITIES[name]["git_blob"]
        assert record["schedule"] == fixture.EXPECTED_SCHEDULES[name]
    assert manifest["identity_contract"] == {
        "fingerprint_domain": "language-mechanics-v2-domain-separated",
        "git_blob_status": "content-derived-before-freeze",
        "partition_fingerprint_overlap": 0,
        "partition_text_overlap": 0,
        "partition_token_overlap": 0,
        "schema_identity": fixture.PARTITION_SCHEMA,
    }
    assert manifest["privacy_contract"] == {
        "invented_only": True,
        "model_calls": 0,
        "network_calls": 0,
        "private_input_reads": 0,
        "runtime_calls": 0,
        "search_calls": 0,
    }


def test_all_authored_strings_are_bounded_invented_and_privacy_safe() -> None:
    forbidden = (
        "http://", "https://", "file://", ".env", "/home/", "api_key",
        "apikey", "authorization:", "bearer ", "system prompt", "@",
    )
    all_strings: list[str] = []
    for kind in fixture.PARTITIONS:
        payload = _artifact_payload(kind)
        all_strings.extend(fixture._inventories(payload)["texts"])
    assert all(len(value) <= 800 for value in all_strings)
    assert not any(fragment in value.lower() for value in all_strings for fragment in forbidden)
    assert not any(
        value[index : index + 5].isdigit()
        for value in all_strings
        for index in range(max(0, len(value) - 4))
    )
    fixture._validate_privacy({"values": all_strings})
    fixture._validate_authored_text_privacy(set(all_strings))
    assert _failure_code(
        fixture._validate_privacy,
        {"invented": "https://invalid.example"},
    ) == "fixture:privacy"
    assert _failure_code(
        fixture._validate_authored_text_privacy,
        {"invented-1234567"},
    ) == "fixture:privacy"


def test_tokens_are_bound_to_actual_case_family_session_and_ordinal() -> None:
    payload = copy.deepcopy(_artifact_payload("development"))
    case = payload["groups"][0]["sessions"][0]["cases"][0]
    case["case_token"] = "v2d-c02"
    case["speaker_token"] = "v2d-sp02-a"
    case["target"]["addressee_token"] = "v2d-ad02-b"
    for candidate in case["candidates"]:
        candidate["addressee_token"] = "v2d-ad02-b"
    resigned = _resign_partition(payload)
    assert _failure_code(
        fixture.validate_partition,
        resigned,
        expected_partition="development",
    ) == "fixture:token"


def test_family_specific_style_bank_and_fact_mode_survive_synchronized_resign() -> None:
    payload = copy.deepcopy(_artifact_payload("selection"))
    case = payload["groups"][0]["sessions"][0]["cases"][0]
    target = case["target"]
    old_marker = target["allowed_style_markers"][0]
    new_marker = "伪造口头标记，"
    target["allowed_style_markers"][0] = new_marker
    for candidate in case["candidates"]:
        if candidate["condition"] in {"L01", "L11", "LM"}:
            candidate["style_markers"][0] = new_marker
            candidate["text"] = candidate["text"].replace(old_marker, new_marker, 1)
    case["fingerprints"] = fixture._case_fingerprints(
        {key: value for key, value in case.items() if key != "fingerprints"}
    )
    resigned = _resign_partition(payload)
    assert _failure_code(
        fixture.validate_partition,
        resigned,
        expected_partition="selection",
    ) == "fixture:style"

    payload = copy.deepcopy(_artifact_payload("final"))
    payload["groups"][0]["sessions"][0]["cases"][0]["target"]["fact_mode"] = "partial_fact"
    resigned = _resign_partition(payload)
    assert _failure_code(
        fixture.validate_partition,
        resigned,
        expected_partition="final",
    ) == "fixture:fact_mode"


def test_missing_mechanics_fields_and_hostile_python_shapes_fail_content_free() -> None:
    payload = copy.deepcopy(_artifact_payload("development"))
    del payload["groups"][0]["sessions"][0]["cases"][0]["target"]["mechanics_contract"]["answer_clause"]
    resigned = _resign_partition(payload)
    assert _failure_code(
        fixture.validate_partition,
        resigned,
        expected_partition="development",
    ) == "fixture:mechanics"

    class HostileKey(str):
        armed = False

        def __hash__(self) -> int:
            if self.armed:
                raise RuntimeError("private-hash-fragment")
            return str.__hash__(self)

    hostile_key = HostileKey("schema")
    payload = copy.deepcopy(_artifact_payload("development"))
    schema = payload.pop("schema")
    payload[hostile_key] = schema
    HostileKey.armed = True
    assert _failure_code(
        fixture.validate_partition,
        payload,
        expected_partition="development",
    ) == "fixture:schema"

    cycle: list[object] = []
    cycle.append(cycle)
    assert _failure_code(fixture._validate_privacy, cycle) == "fixture:privacy"

    class HostileExpected:
        def __eq__(self, other: object) -> bool:
            raise RuntimeError("private-equality-fragment")

    assert _failure_code(
        fixture.validate_partition,
        _artifact_payload("development"),
        expected_partition=HostileExpected(),
    ) == "fixture:partition"


@pytest.mark.parametrize(
    ("mutator", "expected_code"),
    (
        (lambda payload: payload.__setitem__("schema_version", True), "fixture:schema"),
        (lambda payload: payload["condition_order"].reverse(), "fixture:schema"),
        (lambda payload: payload["groups"].pop(), "fixture:topology"),
        (lambda payload: payload["groups"][0]["sessions"][0]["cases"].pop(), "fixture:topology"),
        (lambda payload: payload["groups"][0]["sessions"][0]["cases"][0]["target"]["mechanics_contract"]["probe"].__setitem__("concise_text", "被篡改"), "fixture:length"),
        (lambda payload: payload["groups"][0]["sessions"][0]["cases"][0]["candidates"][0].__setitem__("reply_act", "other"), "fixture:hard_invariant"),
        (lambda payload: payload["groups"][0]["sessions"][0]["cases"][0]["candidates"][4].__setitem__("text", "同步重签也不够"), "fixture:text_shape"),
        (lambda payload: payload["groups"][0]["sessions"][2]["cases"][3]["candidates"][0].__setitem__("text", "不应发言"), "fixture:silence"),
        (lambda payload: payload["groups"][0]["sessions"][0]["cases"][0]["fingerprints"].__setitem__("semantic", "0" * 64), "fixture:fingerprint"),
        (lambda payload: payload["groups"][0]["sessions"][0]["cases"][0].__setitem__("context", "https://invalid.example"), "fixture:fingerprint"),
        (lambda payload: payload["groups"][0].__setitem__("group_token", payload["groups"][1]["group_token"]), "fixture:token"),
        (lambda payload: payload["groups"][0]["sessions"][0]["cases"][0].__setitem__("case_token", "v2s-c01"), "fixture:token"),
    ),
)
def test_synchronized_hostile_partition_tampering_is_rejected(mutator, expected_code: str) -> None:
    payload = copy.deepcopy(_artifact_payload("development"))
    mutator(payload)
    resigned = _resign_partition(payload)
    assert _failure_code(
        fixture.validate_partition,
        resigned,
        expected_partition="development",
    ) == expected_code


def test_noncanonical_hostile_bytes_fail_before_schema_validation() -> None:
    data = _artifact_bytes("development")
    hostile = (
        data[:-1],
        data + b"\n",
        b" " + data,
        data.replace(b'"schema_version":2', b'"schema_version": 2', 1),
        b'{' + b'"duplicate":1,"duplicate":2}\n',
    )
    for value in hostile:
        assert _failure_code(
            fixture.load_and_validate_artifact,
            value,
            kind="development",
        ) == "fixture:canonical"


def test_synchronized_manifest_tamper_cannot_forge_partition_identity() -> None:
    manifest = copy.deepcopy(_artifact_payload("manifest"))
    partitions = {name: _artifact_payload(name) for name in fixture.PARTITIONS}
    rendered = {name: _artifact_bytes(name) for name in fixture.PARTITIONS}
    manifest["partitions"]["development"]["case_count"] = 47
    resigned = canonical.signed_payload("fixture:manifest:v2", manifest)
    assert _failure_code(
        fixture.validate_manifest,
        resigned,
        partitions,
        rendered,
    ) == "fixture:manifest_replay"


def test_fixture_source_is_static_offline_and_has_no_second_json_owner_or_evaluator() -> None:
    path = ROOT / "qq_hermes_bridge/language_mechanics_v2_fixture.py"
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports: set[str] = set()
    calls: set[str] = set()
    definitions: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module)
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                calls.add(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                calls.add(node.func.attr)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            definitions.add(node.name)
    forbidden_import_roots = {
        "asyncio", "http", "json", "multiprocessing", "os", "requests",
        "socket", "subprocess", "threading", "urllib",
    }
    assert not {name.split(".", 1)[0] for name in imports} & forbidden_import_roots
    assert not {
        "dump", "dumps", "load", "loads", "raw_decode", "open_url",
        "run", "Popen", "create_task", "Thread", "Process",
    } & calls
    assert "language_mechanics_v2_study" not in source
    assert "bootstrap" not in source.lower()
    assert "contrast" not in source.lower()
    assert "metric" not in source.lower()
    assert not {"evaluate", "evaluate_file", "score", "bootstrap", "contrast", "gate"} & definitions
    predecessor_basename = "language_" + "realization_factorial_fixture"
    assert predecessor_basename not in source
    assert all(predecessor_basename.encode() not in _artifact_bytes(kind) for kind in EXPECTED_IDENTITIES)
    assert "ensure_ascii" not in source
    assert "allow_nan" not in source
    assert "object_pairs_hook" not in source
    assert "parse_constant" not in source
    assert "def canonical_bytes" not in source
    assert "def strict_loads" not in source
    assert source.count("hashlib.sha1(") == 1
    assert "hashlib.sha256" not in source


def test_import_and_default_module_cli_are_inert(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    before = {kind: _artifact_bytes(kind) for kind in EXPECTED_IDENTITIES}
    monkeypatch.chdir(tmp_path)
    with pytest.warns(RuntimeWarning, match="found in sys.modules"):
        with pytest.raises(SystemExit) as caught:
            runpy.run_module(
                "qq_hermes_bridge.language_mechanics_v2_fixture",
                run_name="__main__",
            )
    assert caught.value.code == 0
    assert list(tmp_path.iterdir()) == []
    assert {kind: _artifact_bytes(kind) for kind in EXPECTED_IDENTITIES} == before


def test_manifest_rejects_mismatched_partition_object_and_canonical_bytes() -> None:
    manifest = _artifact_payload("manifest")
    partitions = {name: _artifact_payload(name) for name in fixture.PARTITIONS}
    rendered = {name: _artifact_bytes(name) for name in fixture.PARTITIONS}
    rendered["development"] = rendered["selection"]
    assert _failure_code(
        fixture.validate_manifest,
        manifest,
        partitions,
        rendered,
    ) == "fixture:manifest_inputs"
