"""Invented proposals exercise shape/source membership, never semantic quality."""
from copy import deepcopy
import json

import pytest

from qq_hermes_bridge import reply_actions, speech_intent as si, turn_understanding


def targets():
    return reply_actions.Targets(101, "999", "222", "200",
        (("p1", "222", "乙", "账号:author"), ("p2", "999", "小岚", "账号:bot")),
        (("m1", "200", "p1", "当前虚构消息", "current"),
         ("m2", "100", "p1", "较早虚构消息", "history")))


def proposal(**changes):
    return {"anchor": "current", "has_point": True, "point": "给出已知的计算结果。",
            "target": "current_sender", "stance": "answer",
            "evidence": [{"kind": "message", "ref": "current"}], "unresolved": [], **changes}


def test_schema_matches_understanding_anchor_and_has_strict_nested_objects():
    schema = si.schema()
    assert schema["type"] == "function" and schema["function"]["name"] == si.NAME
    p = schema["function"]["parameters"]
    assert not p["additionalProperties"]
    assert p["properties"]["anchor"] == turn_understanding.schema()["function"]["parameters"]["properties"]["anchor"]
    assert not p["properties"]["evidence"]["items"]["additionalProperties"]
    assert si.MAX_ARGUMENT_CHARS == 8000
    assert p["properties"]["point"]["maxLength"] == 160


@pytest.mark.parametrize("stance", ["answer", "correct", "supplement", "agree", "empathize", "banter", "disagree"])
@pytest.mark.parametrize("target", ["current_sender", "quoted_sender", "group", "other_person"])
def test_all_declared_choices_accept_without_semantic_classification(stance, target):
    state = si.SpeechIntent(targets())
    assert state.submit(proposal(stance=stance, target=target))
    assert state.has_point() and state.stance == stance and state.target == target
    assert state.point == "给出已知的计算结果。"


@pytest.mark.parametrize("value", [
    {"anchor": "current", "has_point": False},
    proposal(has_point=False, point="", target="", stance="", evidence=[], unresolved=[]),
])
def test_no_point_is_a_valid_proposal_without_selecting_delivery(value):
    state = si.SpeechIntent(targets())
    assert state.submit(value) and not state.has_point()
    assert state.point == "" and state.evidence == [] and state.unresolved == []
    assert state.targets.default_delivery().action == "speak"


@pytest.mark.parametrize("field,value,error", [
    ("extra", "secret", "extra"), ("anchor", "100", "anchor"),
    ("anchor", None, "anchor"), ("has_point", 1, "has_point"),
    ("has_point", "true", "has_point"), ("point", None, "point"),
    ("point", "", "point"), ("point", "  ", "point"),
    ("point", "x" * 161, "point"), ("target", "anyone", "target"),
    ("target", "", "target"), ("stance", "unknown", "stance"),
    ("stance", "", "stance"), ("evidence", {}, "evidence"),
    ("evidence", [{"kind": "message", "ref": "current"}] * 9, "evidence"),
    ("evidence", [{"kind": "message", "ref": "current", "text": "private"}], "evidence[0]"),
    ("evidence", [{"kind": "foreign", "ref": "current"}], "evidence[0].kind"),
    ("evidence", [{"kind": "message", "ref": "x" * 81}], "evidence[0].ref"),
    ("evidence", [{"kind": "message", "ref": ""}], "evidence[0].ref"),
    ("evidence", [{"kind": "message", "ref": 100}], "evidence[0].ref"),
    ("evidence", [{"kind": "message"}], "evidence[0].ref"),
    ("evidence", [{"kind": "message", "ref": "foreign-private-key"}], "evidence[0].ref"),
    ("evidence", [{"kind": "image", "ref": "2"}], "evidence[0].ref"),
    ("evidence", [{"kind": "observation", "ref": "o2"}], "evidence[0].ref"),
    ("unresolved", "missing", "unresolved"), ("unresolved", ["x"] * 5, "unresolved"),
    ("unresolved", ["x" * 241], "unresolved[0]"),
    ("unresolved", [" "], "unresolved[0]"), ("unresolved", [1], "unresolved[0]"),
])
def test_rejects_bad_fields_atomically_with_specific_content_free_error(field, value, error):
    state = si.SpeechIntent(targets(), image_count=lambda: 1, observations={"o1"})
    assert state.submit(proposal())
    accepted = deepcopy(state.proposal)
    assert not state.submit(proposal(**{field: value}))
    assert error in state.error and state.proposal == accepted
    assert "foreign-private-key" not in state.error and "给出已知" not in repr(state)


@pytest.mark.parametrize("field", ["anchor", "has_point", "point", "target", "stance"])
def test_required_fields_have_specific_errors(field):
    value = proposal()
    del value[field]
    state = si.SpeechIntent(targets())
    assert not state.submit(value) and field in state.error


@pytest.mark.parametrize("stance", ["answer", "correct"])
def test_factual_stance_requires_source_or_unresolved(stance):
    state = si.SpeechIntent(targets())
    assert not state.submit(proposal(stance=stance, evidence=[]))
    assert "evidence" in state.error and "unresolved" in state.error
    assert state.submit(proposal(stance=stance, evidence=[], unresolved=["数值尚待核实"]))


@pytest.mark.parametrize("stance", ["supplement", "agree", "empathize", "banter", "disagree"])
def test_nonfactual_stances_can_omit_sources(stance):
    assert si.SpeechIntent(targets()).submit(proposal(stance=stance, evidence=[]))


def test_no_point_rejects_nonempty_point_but_still_checks_any_supplied_sources():
    state = si.SpeechIntent(targets())
    assert not state.submit(proposal(has_point=False)) and "point" in state.error
    assert not state.submit(proposal(has_point=False, point="", evidence=[{"kind": "image", "ref": "9"}]))
    assert "evidence[0].ref" in state.error


def test_source_aliases_normalize_and_dynamic_image_observations_are_bound():
    count = [0]
    observations = set()
    state = si.SpeechIntent(targets(), image_count=lambda: count[0], observations=observations)
    value = proposal(evidence=[{"kind": "message", "ref": "m2"}, {"kind": "image", "ref": "1"},
                               {"kind": "observation", "ref": "o1"}])
    assert not state.submit(value)
    count[0] = 1
    assert not state.submit(value)
    observations.add("o1")
    assert state.submit(value)
    assert state.evidence[0]["ref"] == "100" and value["evidence"][0]["ref"] == "m2"
    value["point"] = "改写输入不会改写已提交要点"
    assert state.point != value["point"]
    refs = state.evidence
    refs.clear()
    assert len(state.evidence) == 3


def test_source_revocation_prevents_submission_and_use_of_accepted_content():
    live = [True]
    state = si.SpeechIntent(targets(), available=lambda: live[0])
    assert state.submit(proposal())
    live[0] = False
    assert not state.has_point() and not state.point and not state.evidence
    assert "给出已知" not in state.result()
    assert not state.submit(proposal()) and state.error_code == "source_changed"


def test_exact_boundaries_and_argument_budget(monkeypatch):
    state = si.SpeechIntent(targets(), observations={"o" * 80})
    value = proposal(point="点" * 160, evidence=[{"kind": "observation", "ref": "o" * 80}] * 8,
                     unresolved=["疑" * 240] * 4)
    assert state.submit(value)
    encoded = len(json.dumps(value, ensure_ascii=False))
    monkeypatch.setattr(si, "MAX_ARGUMENT_CHARS", encoded)
    assert state.submit(value)
    monkeypatch.setattr(si, "MAX_ARGUMENT_CHARS", encoded - 1)
    assert not state.submit(value) and state.error_code == "argument_limit"


@pytest.mark.parametrize("value", [None, [], True, "{}"])
def test_nonobjects_rejected(value):
    state = si.SpeechIntent(targets())
    assert not state.submit(value) and state.error


@pytest.mark.parametrize("ref", ["12", "#12"])
def test_visible_history_evidence_uses_same_source_mapping_as_understanding(ref):
    state = si.SpeechIntent(targets(), visible_history=(("100", 12),))
    value = proposal(evidence=[{"kind": "message", "ref": ref}])
    assert state.submit(value) and state.evidence == [{"kind": "message", "ref": "100"}]
    assert not si.SpeechIntent(targets()).submit(value)
    assert not si.SpeechIntent(targets(), visible_history=(("foreign", 12),)).submit(value)
