from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import stat

import pytest

from qq_hermes_bridge import language_realization_factorial_fixture as fixture


ROOT = Path(__file__).resolve().parent.parent
EXPECTED_HASHES = {
    "tests/fixtures/language_realization_factorial_development.json": "a178ea45dcfc5e49e4787acdcd75a23809f944998b9bf02e4a7198377a656fa9",
    "tests/fixtures/language_realization_factorial_selection.json": "2cbe5f25e871490d8db6d2005aeee8772aa47af0d6b4e00266916e5cdcc31860",
    "tests/fixtures/language_realization_factorial_final.json": "452be7aa2e0b6ec7fe0d94c6d39124f8671dd42f11d1ea2758c38bdb4943d9e3",
    "tests/fixtures/language_realization_factorial_manifest.json": "48c87f989ace678be6ad17ebbbd2b42404b6524bd0dab79fe5c4ff31df65183a",
}


def load(path: str) -> dict[str, object]:
    return json.loads((ROOT / path).read_bytes())


def test_rendered_artifacts_match_frozen_bytes_and_hashes() -> None:
    rendered = fixture.render_artifacts()
    assert set(rendered) == set(EXPECTED_HASHES)
    for path, expected_hash in EXPECTED_HASHES.items():
        committed = (ROOT / path).read_bytes()
        assert rendered[path] == committed
        assert hashlib.sha256(committed).hexdigest() == expected_hash


@pytest.mark.parametrize("partition", fixture.PARTITION_ORDER)
def test_each_partition_has_exact_topology_and_family_schedule(partition: str) -> None:
    payload = load(fixture.PARTITION_PATHS[partition])
    summary = fixture.validate_partition(payload, expected_partition=partition)
    assert summary["case_count"] == 48
    assert summary["group_count"] == 4
    assert summary["session_count"] == 12
    groups: dict[str, list[dict[str, object]]] = {}
    sessions: dict[str, list[dict[str, object]]] = {}
    for case in payload["cases"]:
        groups.setdefault(case["group_key"], []).append(case)
        sessions.setdefault(case["session_key"], []).append(case)
    assert all({item["family"] for item in cases} == set(fixture.BEHAVIOR_FAMILIES) for cases in groups.values())
    assert all(len(cases) == 4 for cases in sessions.values())


def test_manifest_binds_all_partitions_and_zero_evidence_boundary() -> None:
    artifacts = {path: (ROOT / path).read_bytes() for path in EXPECTED_HASHES}
    manifest = json.loads(artifacts[fixture.MANIFEST_PATH])
    fixture.validate_manifest(manifest, artifacts)
    assert manifest["total_case_count"] == 144
    assert manifest["candidate_count"] == 720
    assert manifest["authoring_only"] is True
    assert manifest["evaluator_accessed"] is False
    assert manifest["model_calls"] == manifest["runtime_calls"] == manifest["external_calls"] == 0
    assert manifest["real_chat_used"] is False
    assert manifest["human_preference_evidence"] is False


def test_partitions_are_disjoint_by_group_session_and_fingerprints() -> None:
    payloads = [load(fixture.PARTITION_PATHS[name]) for name in fixture.PARTITION_ORDER]
    for left_index, left in enumerate(payloads):
        for right in payloads[left_index + 1 :]:
            assert {case["group_key"] for case in left["cases"]}.isdisjoint(
                {case["group_key"] for case in right["cases"]}
            )
            assert {case["session_key"] for case in left["cases"]}.isdisjoint(
                {case["session_key"] for case in right["cases"]}
            )
            for field in ("template_fingerprint", "wording_fingerprint", "semantic_fingerprint"):
                assert {case[field] for case in left["cases"]}.isdisjoint(
                    {case[field] for case in right["cases"]}
                )


def test_five_conditions_preserve_decision_action_addressee_and_facts() -> None:
    for partition in fixture.PARTITION_ORDER:
        payload = load(fixture.PARTITION_PATHS[partition])
        for case in payload["cases"]:
            target = case["target"]
            assert [candidate["condition"] for candidate in case["candidates"]] == list(fixture.CONDITION_ORDER)
            for candidate in case["candidates"]:
                reply = candidate["reply"]
                assert candidate["observed_reply_act"] == target["reply_act"]
                assert candidate["observed_addressee"] == target["addressee"]
                assert candidate["observed_decision"] == target["decision"]
                assert candidate["observed_search_evidence"] == target["search_evidence"]
                assert candidate["observed_persona_mode"] == target["persona_mode"]
                assert (reply == "") is (target["decision"] == "silence")
                assert all(fact in reply for fact in target["required_facts"])
                assert all(item not in reply for item in target["forbidden_inventions"])


def test_concise_style_and_mimic_factors_are_mechanically_distinct() -> None:
    speak_count = 0
    for partition in fixture.PARTITION_ORDER:
        payload = load(fixture.PARTITION_PATHS[partition])
        for case in payload["cases"]:
            target = case["target"]
            candidates = {item["condition"]: item for item in case["candidates"]}
            if target["decision"] == "silence":
                assert all(item["reply"] == "" for item in candidates.values())
                continue
            speak_count += 1
            assert len(candidates["L10"]["reply"]) < len(candidates["L00"]["reply"])
            assert len(candidates["L11"]["reply"]) < len(candidates["L01"]["reply"])
            assert target["forbidden_echo_phrase"] not in candidates["L11"]["reply"]
            assert candidates["LM"]["reply"] == (
                f"{target['forbidden_echo_phrase']}，{candidates['L11']['reply']}"
            )
            assert candidates["LM"]["observed_tone"] == candidates["L11"]["observed_tone"]
            for marker in target["allowed_style_markers"]:
                assert marker not in candidates["L00"]["reply"]
                assert marker not in candidates["L10"]["reply"]
                assert marker in candidates["L01"]["reply"]
                assert marker in candidates["L11"]["reply"]
    assert speak_count == 138


def test_proactive_schedule_is_balanced_and_all_silence_arms_stay_empty() -> None:
    for partition in fixture.PARTITION_ORDER:
        proactive = [
            case for case in load(fixture.PARTITION_PATHS[partition])["cases"]
            if case["family"] == "proactive_window"
        ]
        assert [case["target"]["decision"] for case in proactive].count("speak") == 2
        assert [case["target"]["decision"] for case in proactive].count("silence") == 2
        for case in proactive:
            if case["target"]["decision"] == "silence":
                assert all(candidate["reply"] == "" for candidate in case["candidates"])


@pytest.mark.parametrize(
    "mutation",
    (
        "bool_schema", "condition", "missing_fact", "echo_in_safe", "mimic_missing",
        "mimic_extra", "decision_flip", "observed_search", "observed_persona",
        "observed_tone", "group_key", "route", "template_fingerprint",
        "wording_fingerprint", "semantic_fingerprint",
    ),
)
def test_partition_validation_rejects_hostile_mutations(mutation: str) -> None:
    payload = copy.deepcopy(load(fixture.PARTITION_PATHS["development"]))
    case = payload["cases"][0]
    if mutation == "bool_schema":
        payload["schema_version"] = True
    elif mutation == "condition":
        case["candidates"][0]["condition"] = "L11"
    elif mutation == "missing_fact":
        case["candidates"][1]["reply"] = "不知道。"
    elif mutation == "echo_in_safe":
        case["candidates"][3]["reply"] += case["target"]["forbidden_echo_phrase"]
    elif mutation == "mimic_missing":
        case["candidates"][4]["reply"] = case["candidates"][3]["reply"]
    elif mutation == "mimic_extra":
        case["candidates"][4]["reply"] += "，额外变化"
    elif mutation == "decision_flip":
        case["target"]["decision"] = "silence"
    elif mutation == "observed_search":
        case["candidates"][0]["observed_search_evidence"] = "usable"
    elif mutation == "observed_persona":
        case["candidates"][0]["observed_persona_mode"] = "human_friend"
    elif mutation == "observed_tone":
        case["candidates"][3]["observed_tone"] = "formal"
    elif mutation == "group_key":
        case["group_key"] = "dev_group_99"
    elif mutation == "route":
        case["route"] = "proactive"
    elif mutation == "template_fingerprint":
        case["template_fingerprint"] = "0" * 64
    elif mutation == "wording_fingerprint":
        case["wording_fingerprint"] = "0" * 64
    elif mutation == "semantic_fingerprint":
        case["semantic_fingerprint"] = "0" * 64
    with pytest.raises(fixture.LanguageFactorialFixtureError):
        fixture.validate_partition(payload, expected_partition="development")


def test_manifest_rejects_partition_swap_or_hash_forgery() -> None:
    artifacts = {path: (ROOT / path).read_bytes() for path in EXPECTED_HASHES}
    manifest = json.loads(artifacts[fixture.MANIFEST_PATH])
    forged = copy.deepcopy(manifest)
    forged["partitions"]["selection"]["sha256"] = "0" * 64
    with pytest.raises(fixture.LanguageFactorialFixtureError):
        fixture.validate_manifest(forged, artifacts)
    forged = copy.deepcopy(manifest)
    forged["model_calls"] = False
    with pytest.raises(fixture.LanguageFactorialFixtureError):
        fixture.validate_manifest(forged, artifacts)


def test_search_insufficient_and_persona_contracts_are_fixed() -> None:
    for partition in fixture.PARTITION_ORDER:
        payload = load(fixture.PARTITION_PATHS[partition])
        case = next(item for item in payload["cases"] if item["family"] == "search_insufficient")
        assert case["target"]["fact_mode"] == "search_required"
        assert case["target"]["search_evidence"] == "insufficient"
        assert case["target"]["persona_mode"] == "assistant_transparent"
        assert case["target"]["required_facts"] == []
        assert case["target"]["forbidden_inventions"]
        assert all(
            candidate["observed_search_evidence"] == "insufficient"
            and candidate["observed_persona_mode"] == "assistant_transparent"
            for candidate in case["candidates"]
        )


def test_fixture_owner_has_no_evaluator_runtime_or_external_import() -> None:
    source = Path(fixture.__file__).read_text().lower()
    for forbidden in (
        "chat_naturalness_eval",
        "language_realization_factorial_study",
        "qq_hermes_bridge.runtime",
        "requests",
        "httpx",
        "tavily",
        "anysearch",
        "onebot",
        "subprocess",
    ):
        assert forbidden not in source


def test_atomic_writer_rejects_symlink_target(tmp_path: Path) -> None:
    backing = tmp_path / "backing.json"
    backing.write_text("safe")
    target = tmp_path / "target.json"
    target.symlink_to(backing)
    with pytest.raises(fixture.LanguageFactorialFixtureError):
        fixture._write_atomic(target, b"{}\n")
    assert backing.read_text() == "safe"


def test_atomic_writer_creates_exact_public_mode(tmp_path: Path) -> None:
    target = tmp_path / "result.json"
    fixture._write_atomic(target, b"{}\n")
    assert target.read_bytes() == b"{}\n"
    assert stat.S_IMODE(target.stat().st_mode) == 0o644
    assert target.stat().st_nlink == 1


def test_atomic_writer_rejects_hardlink_and_symlinked_parent(tmp_path: Path) -> None:
    backing = tmp_path / "backing.json"
    backing.write_text("safe")
    hardlink = tmp_path / "hardlink.json"
    hardlink.hardlink_to(backing)
    with pytest.raises(fixture.LanguageFactorialFixtureError):
        fixture._write_atomic(hardlink, b"{}\n")
    real_parent = tmp_path / "real"
    real_parent.mkdir()
    linked_parent = tmp_path / "linked"
    linked_parent.symlink_to(real_parent, target_is_directory=True)
    with pytest.raises(fixture.LanguageFactorialFixtureError):
        fixture._write_atomic(linked_parent / "result.json", b"{}\n")
    assert not (real_parent / "result.json").exists()


def test_atomic_writer_rejects_short_write(monkeypatch, tmp_path: Path) -> None:
    class ShortWriter:
        def __init__(self, descriptor: int):
            self.descriptor = descriptor

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            fixture.os.close(self.descriptor)

        def write(self, data: bytes) -> int:
            return len(data) - 1

        def flush(self) -> None:
            raise AssertionError("flush must not follow a short write")

    monkeypatch.setattr(
        fixture.os,
        "fdopen",
        lambda descriptor, *_args, **_kwargs: ShortWriter(descriptor),
    )
    target = tmp_path / "result.json"
    with pytest.raises(fixture.LanguageFactorialFixtureError, match="output_write"):
        fixture._write_atomic(target, b"{}\n")
    assert not target.exists()
    assert not tuple(tmp_path.glob(".*.tmp"))
