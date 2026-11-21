"""Invented assertions only; never opens a live memory store."""
import copy
import json
import sqlite3

import pytest

from qq_hermes_bridge import memory_assertions as m
from qq_hermes_bridge.background_facts_repository import BackgroundFactRepository
from qq_hermes_bridge import background_facts_repository as repository_module
from qq_hermes_bridge.memory_assertion_repository import TABLE_COLUMNS

NOW = 1_800_000_000
UNKNOWN = {"type": "unknown", "start": None, "end": None, "description": None}
SOURCES = [{"source": "turn-one", "nature": "message", "author": "member-one",
            "text": "我在星河大学上学。星河大学在武汉。", "observed_at": NOW, "roots": ["turn-one"], "message_id": "101"}]


def entity(typ, ident, label):
    return {"type": typ, "id": ident, "label": label}


def assertion(ident="a", **updates):
    value = {"id": ident, "subject": entity("account", "member-one", "甲"), "predicate": "studies_at",
             "object": entity("organization", "school-one", "星河大学"), "polarity": "positive", "valid_time": copy.deepcopy(UNKNOWN),
             "place": None, "kind": "asserted", "evidence": [{"source": "turn-one", "quote": "我在星河大学上学"}],
             "premises": [], "rule_id": None, "confidence": {"score": 0.85, "basis": "本人说的"}, "supersedes": []}
    value.update(updates)
    return value


def batch(*assertions, **updates):
    result = {"version": 1, "predicates": [], "rules": [], "assertions": list(assertions), "retractions": []}
    result.update(updates)
    return result


@pytest.fixture
def repo(tmp_path):
    r = BackgroundFactRepository(tmp_path / "123")
    r.initialize_assertions()
    return r


def commit(repo, value, **kwargs):
    return repo.commit_organization(value, SOURCES, group_id=123, checkpoint="checkpoint", now=NOW, **kwargs)


def conclusions():
    school = assertion("b", subject=entity("organization", "school-one", "星河大学"), predicate="located_in",
                       object=entity("place", "city-one", "武汉"), evidence=[{"source": "turn-one", "quote": "星河大学在武汉"}])
    city = assertion("c", predicate="school_city", object=entity("place", "city-one", "武汉"),
                     kind="derived", evidence=[], premises=["a", "b"], rule_id="school-city")
    return batch(assertion(), school, city, rules=[{"id": "school-city", "description": "就读机构所在地为学校城市", "assumptions": []}])


def test_schema_version_and_existing_owner_export(repo):
    c = sqlite3.connect(repo.database_path)
    assert c.execute("PRAGMA user_version").fetchone()[0] == 2
    c.close()
    assert "memory_assertions" in repo.export_private()["structured_memory"]


def test_duplicate_roots_do_not_raise_confidence_or_refresh_time(repo):
    commit(repo, conclusions())
    original = {a["predicate"]: a for a in repo.query_assertions(now=NOW)}
    assert original["school_city"]["roots"] == ["turn-one"]
    assert original["school_city"]["confidence"]["score"] == .85
    value = conclusions()
    value["assertions"][0]["confidence"]["score"] = .99
    commit(repo, value)
    for a in repo.query_assertions(now=NOW + 86400 * 1000):
        assert a["recorded_at"] == NOW
        assert a["supported_at"] == NOW
        assert a["confidence"]["score"] == original[a["predicate"]]["confidence"]["score"]
        assert a["retrieval_priority"] < a["confidence"]["score"]


def test_unknown_is_not_negative_and_date_filter_not_current(repo):
    commit(repo, batch(assertion(), assertion("negative", polarity="negative")))
    assert len(repo.query_assertions()) == 2
    assert repo.query_assertions(after=NOW - 1) == []
    assert len(repo.query_assertions(now=NOW + 86400 * 10000)) == 2


@pytest.mark.parametrize("mutate", [
    lambda b: b["assertions"][0].pop("place"),
    lambda b: b["assertions"][0].update(extra="field"),
    lambda b: b["assertions"][0]["confidence"].update(score=float("nan")),
    lambda b: b["assertions"][0]["valid_time"].update(start="2026-10-15T10:00:00"),
    lambda b: b["assertions"][0]["valid_time"].update(start="2026-10-15T10:00:00+08:00"),
    lambda b: b["assertions"][0]["evidence"][0].update(quote="原文没有说过"),
    lambda b: b["assertions"][0]["subject"].update(id="invented-unbound-account"),
    lambda b: b["assertions"][0]["object"].update(type="place"),
])
def test_invalid_batch_rolls_back_everything(repo, mutate):
    value = batch(assertion())
    mutate(value)
    with pytest.raises((ValueError, TypeError)):
        commit(repo, value)
    assert repo.query_assertions() == []
    assert repo.organization_state()["checkpoint"] == ""


def test_unknown_time_keeps_approximate_description_without_invented_endpoint(repo):
    value = batch(assertion(valid_time={**UNKNOWN, 'description': '这学期，具体日期未知'}))
    commit(repo, value)
    rows = repo.query_assertions()
    assert rows[0]['valid_time'] == value['assertions'][0]['valid_time']
    assert repo.organization_state()["checkpoint"] == "checkpoint"


def test_cross_group_cycle_and_unproven_time_rejected(repo):
    with pytest.raises(ValueError):
        repo.commit_organization(batch(assertion()), SOURCES, group_id=124, checkpoint="x")
    value = conclusions()
    value["assertions"][-1]["premises"] = ["c"]
    with pytest.raises(ValueError):
        commit(repo, value)
    value = conclusions()
    value["assertions"][-1]["valid_time"] = {"type": "instant", "start": "2026-10-15T10:00:00+08:00",
                                            "end": "2026-10-15T10:00:00+08:00", "description": None}
    with pytest.raises(ValueError):
        commit(repo, value)


def test_assumptions_require_hypothesis(repo):
    value = conclusions()
    value["rules"][0]["assumptions"] = ["人在学校附近"]
    with pytest.raises(ValueError):
        commit(repo, value)
    value["assertions"][-1]["kind"] = "hypothesis"
    commit(repo, value)
    assert next(a for a in repo.query_assertions() if a["kind"] == "hypothesis")["confidence"]["score"] <= .75


def test_delete_propagates_only_dependencies_and_does_not_restore(repo):
    value = conclusions()
    commit(repo, value)
    a = next(a for a in repo.query_assertions() if a["predicate"] == "studies_at")
    assert repo.delete_assertions([a["id"]], now=NOW) == 2
    # The school's location shares the same original message but remains intact.
    assert [a["predicate"] for a in repo.query_assertions()] == ["located_in"]
    assert commit(repo, value) == 1
    assert [a["predicate"] for a in repo.query_assertions()] == ["located_in"]
    assert "星河大学" not in json.dumps([r for r in repo.export_private()["structured_memory"]["memory_assertions"] if r["status"] == "deleted"], ensure_ascii=False)


def test_correction_invalidates_downstream_and_preserves_new_record(repo):
    commit(repo, conclusions())
    old = next(a for a in repo.query_assertions() if a["predicate"] == "studies_at")
    corrected = assertion("fix", object=entity("organization", "school-two", "远山大学"), supersedes=[old["id"]],
                          evidence=[{"source": "correction", "quote": "不是星河大学，我在远山大学"}])
    source = {**SOURCES[0], "source": "correction", "text": "不是星河大学，我在远山大学。", "roots": ["correction"], "observed_at": NOW + 10}
    repo.commit_organization(batch(corrected), [source], group_id=123, checkpoint="corrected", now=NOW + 10)
    assert not any(a["predicate"] == "school_city" for a in repo.query_assertions())
    assert next(a for a in repo.query_assertions() if a["predicate"] == "studies_at")["object"]["id"] == "school-two"
    assert len(repo.query_assertions(include_inactive=True)) == 4


def test_history_exclusion_covers_assertions_and_inferences(repo):
    commit(repo, conclusions())
    assert repo.query_assertions(excluded={"turn-one"}) == []


def test_predicate_registry_is_extensible_but_definition_is_fixed(repo):
    predicate = {"name": "likes_dragon_racing", "subject_types": ["account"], "object_types": ["concept"],
                 "description": "开放话题偏好", "half_life_days": 730}
    a = assertion(predicate=predicate["name"], object=entity("concept", "race", "龙竞速"))
    commit(repo, batch(a, predicates=[predicate]))
    predicate["half_life_days"] = 1
    with pytest.raises(ValueError):
        commit(repo, batch(a, predicates=[predicate]))


def test_duplicate_json_keys_rejected():
    with pytest.raises(ValueError):
        m.parse_batch('{"version":1,"version":1,"predicates":[],"rules":[],"assertions":[],"retractions":[]}')


def downgrade_fixture(repo):
    """Construct the exact v1 schema in a TEMPORARY test database only."""
    c = sqlite3.connect(repo.database_path)
    for table in TABLE_COLUMNS:
        c.execute(f"DROP TABLE {table}")
    c.execute("UPDATE schema_meta SET value='1'")
    c.execute("PRAGMA user_version=1")
    c.commit()
    c.close()


def test_v1_migration_preserves_observations_and_backup(repo, tmp_path):
    from test_background_facts import observation
    repo.store_observation(observation("original"))
    downgrade_fixture(repo)
    before = repo.export_private()["observations"]
    backup = repo.database_path.parent / "original-v1.sqlite3"
    repo.backup_to(backup)
    repo.initialize_assertions()
    assert repo.export_private()["observations"] == before
    c = sqlite3.connect(backup)
    assert c.execute("PRAGMA user_version").fetchone()[0] == 1
    c.close()
    commit(repo, conclusions())
    assert len(repo.query_assertions()) == 3


def test_failed_migration_rolls_back_to_exact_v1(repo, monkeypatch):
    downgrade_fixture(repo)
    monkeypatch.setattr(repository_module, "SCHEMA_SQL", (*repository_module.SCHEMA_SQL, "INVALID SQL"))
    with pytest.raises(sqlite3.DatabaseError):
        repo.initialize_assertions()
    c = sqlite3.connect(repo.database_path)
    assert c.execute("PRAGMA user_version").fetchone()[0] == 1
    assert not c.execute("SELECT name FROM sqlite_master WHERE name='memory_assertions'").fetchone()
    c.close()


def test_partial_schema_is_rejected_without_repair(repo):
    downgrade_fixture(repo)
    c = sqlite3.connect(repo.database_path)
    c.execute("CREATE TABLE memory_jobs (arbitrary TEXT)")
    c.commit()
    c.close()
    with pytest.raises(sqlite3.DatabaseError):
        repo.initialize_assertions()


def test_admin_delete_and_disable_use_existing_fact_entrypoints(repo):
    commit(repo, conclusions())
    a = next(a for a in repo.query_assertions() if a["predicate"] == "studies_at")
    assert repo.set_enabled(a["id"], False) == "disabled"
    assert [a["predicate"] for a in repo.query_assertions()] == ["located_in"]
    assert repo.set_enabled(a["id"], True) == "enabled"
    assert repo.delete_fact(a["id"]) == "deleted"
    assert repo.set_enabled(a["id"], True) == "deleted"


def test_person_delete_is_durable_but_does_not_delete_school_location(repo):
    commit(repo, conclusions())
    assert repo.delete_subject("member-one") >= 2
    assert commit(repo, conclusions()) == 1
    assert [a["predicate"] for a in repo.query_assertions()] == ["located_in"]


def test_query_tool_accepts_subject_and_time_and_native_schema(repo, tmp_path):
    from qq_hermes_bridge import answer_agent, answer_tools, memory_tools
    from types import SimpleNamespace
    commit(repo, conclusions())
    episode_repo = SimpleNamespace(group_id=123, history_excluded_turn_keys=lambda: frozenset())
    tools = memory_tools.MemoryTools(episode_repo, None, fact_repository=repo)
    result = json.loads(tools.execute({"action": "query_facts", "predicate": "school_city"}))
    assert len(result["assertions"]) == 1
    assert result["rules"][0]["id"] == "school-city"
    assert json.loads(tools.execute({"action": "query_facts", "after": "2026-10-01"}))["assertions"] == []
    assert "日期" in tools.execute({"action": "query_facts", "after": "invalid"})
    assert "query_facts" in {t["function"]["name"] for t in answer_tools.enabled_tools(memory=True, web=False, images=False)}
    spec = next(t for t in answer_agent.TOOLS if t["function"]["name"] == "query_facts")
    assert answer_agent.valid_arguments({"subject": "123456", "limit": 4}, spec)


def test_retraction_needs_specific_new_quote_and_preserves_provenance(repo):
    commit(repo, conclusions())
    original = next(a for a in repo.query_assertions() if a["predicate"] == "studies_at")
    retraction = {"id": original["id"], "evidence": [{"source": "turn-one", "quote": "我在星河大学上学"}], "reason": "更正"}
    with pytest.raises(ValueError):
        commit(repo, batch(retractions=[retraction]))
    source = {**SOURCES[0], "source": "fix", "roots": ["fix"], "text": "之前说就读星河大学是开玩笑。"}
    retraction["evidence"] = [{"source": "fix", "quote": source["text"]}]
    repo.commit_organization(batch(retractions=[retraction]), [source], group_id=123, checkpoint="fixed")
    assert not any(a["predicate"] == "school_city" for a in repo.query_assertions())
    old = next(a for a in repo.query_assertions(include_inactive=True) if a["id"] == original["id"])
    assert old["retraction"]["evidence"][0]["quote"] == source["text"]


def test_stale_checkpoint_cannot_overwrite_new_progress(repo):
    commit(repo, batch(assertion()))
    with pytest.raises(ValueError):
        repo.commit_organization(batch(), [], group_id=123, checkpoint="older", expected_checkpoint="")
    assert repo.organization_state()["checkpoint"] == "checkpoint"


def test_person_weighting_helps_when_current_message_only_says_i(repo):
    commit(repo, conclusions())
    assert repo.query_assertions(query="我呢", participant_keys=["member-one"])


@pytest.mark.parametrize("query", ["星海酒店", "学海餐厅", "星海 酒店"])
def test_multichar_fact_query_does_not_recall_unrelated_shared_han(repo, query):
    commit(repo, batch(assertion()))
    assert repo.query_assertions(query=query) == []


@pytest.mark.parametrize("query", ["星河大学", "星河", "大学", "甲", "甲，酒店", "甲 酒店"])
def test_fact_query_keeps_phrases_and_explicit_single_character_terms(repo, query):
    commit(repo, batch(assertion()))
    assert len(repo.query_assertions(query=query)) == 1


def test_fact_query_filters_and_deletion_survive_token_refinement(repo):
    commit(repo, conclusions())
    rows = repo.query_assertions(subject="member-one", predicate="studies_at")
    assert len(rows) == 1
    assert repo.query_assertions(query="星河", subject="other-member") == []
    assert repo.query_assertions(query="星河", excluded={"turn-one"}) == []
    repo.delete_assertions([rows[0]["id"]], now=NOW)
    assert repo.query_assertions(query="星河", subject="member-one") == []


def test_dated_history_survives_decay_and_does_not_become_current(repo):
    from datetime import datetime
    year = {"type": "interval", "start": "2025-01-01T00:00:00+08:00", "end": "2025-12-31T23:59:59+08:00", "description": "去年"}
    commit(repo, batch(assertion(valid_time=year)))
    in_2025 = datetime.fromisoformat("2025-06-01T00:00:00+08:00").timestamp()
    rows = repo.query_assertions(after=in_2025, before=in_2025 + 86400, now=NOW + 86400 * 10000)
    assert rows[0]["valid_time"] == year
    assert rows[0]["retrieval_priority"] < 0.001
    assert rows[0]["confidence"]["score"] == .85
    assert repo.query_assertions(after=NOW) == []


def test_legacy_summaries_cannot_become_quotes_and_follow_legacy_lifecycle(repo):
    from test_background_facts import observation
    stored = repo.store_observation(observation("legacy", subject="member-one", speaker="member-one", self_claim=True))
    source = repo.legacy_assertion_sources()[0]
    value = assertion(evidence=[{"source": source["source"], "quote": "伪造原话"}])
    with pytest.raises(ValueError):
        repo.commit_organization(batch(value), [source], group_id=123, checkpoint="x")
    value["evidence"][0]["quote"] = None
    repo.commit_organization(batch(value), [source], group_id=123, checkpoint="x")
    assert repo.query_assertions()[0]["evidence"][0]["nature"] == "legacy_summary"
    assert repo.set_enabled(stored.fact_key, False) == "disabled"
    assert repo.query_assertions() == []
    assert repo.delete_fact(stored.fact_key) == "deleted"
    assert repo.query_assertions(include_inactive=True) == []


def test_later_invalidation_cannot_change_deleted_descendant_status(repo):
    commit(repo, conclusions())
    rows = repo.query_assertions()
    child = next(a for a in rows if a["predicate"] == "school_city")
    parent = next(a for a in rows if a["predicate"] == "studies_at")
    repo.delete_assertions([child["id"]])
    repo.set_enabled(parent["id"], False)
    assert all(a["id"] != child["id"] for a in repo.query_assertions(include_inactive=True))
