"""P0 structural checks only: semantic gold and ratings belong to humans."""

from collections import Counter
import json
from pathlib import Path

import pytest


FIXTURE = Path(__file__).parent / "fixtures" / "group_speech_intent.json"
FAMILIES = {
    "direct-question", "unanswered-question", "incorrect-information", "banter",
    "emotion", "interleaved-topics", "ellipsis", "silence", "bot-mentioned",
    "old-bot-quote", "image-related", "disagreement",
}
GOLD_TEXT_FIELDS = {"speaker", "subject", "reference", "addressed_to"}


def load_fixture():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_fixture_envelope_and_scenario_coverage():
    data = load_fixture()
    assert set(data) == {"version", "provenance", "annotation", "cases"}
    assert type(data["version"]) is int and data["version"] == 1
    assert isinstance(data["provenance"], str) and data["provenance"].strip()
    assert isinstance(data["annotation"], str) and data["annotation"].strip()
    cases = data["cases"]
    assert isinstance(cases, list) and len(cases) >= 24
    ids = [case["id"] for case in cases]
    assert len(set(ids)) == len(ids)
    families = Counter(identity.rsplit("-", 1)[0] for identity in ids)
    assert set(families) == FAMILIES
    assert all(2 <= count <= 3 for count in families.values())


# Index-based parametrization keeps missing-fixture errors in test execution,
# making the initial red test explicit without breaking suite collection.
@pytest.mark.parametrize("index", range(32))
def test_case_schema_allows_pending_or_human_gold(index):
    case = load_fixture()["cases"][index]
    assert set(case) == {
        "id", "critical", "history", "images", "current", "actual_at", "expected",
    }
    assert isinstance(case["id"], str) and case["id"].strip()
    assert type(case["critical"]) is bool
    assert type(case["actual_at"]) is bool
    assert isinstance(case["history"], list)
    assert all(isinstance(row, str) and row.strip() for row in case["history"])
    assert isinstance(case["images"], dict)
    for ref, observation in case["images"].items():
        assert ref.isascii() and ref.isdigit() and int(ref) > 0
        assert isinstance(observation, str) and observation.strip()
    assert isinstance(case["current"], str) and case["current"].strip()
    expected = case["expected"]
    assert set(expected) == GOLD_TEXT_FIELDS | {
        "action", "has_point", "point_ok", "point_bad", "human_flavor",
    }
    for field in GOLD_TEXT_FIELDS:
        value = expected[field]
        assert value is None or (isinstance(value, str) and value.strip())
    assert expected["action"] in (None, "speak", "silence")
    assert expected["has_point"] is None or type(expected["has_point"]) is bool
    for field in ("point_ok", "point_bad"):
        assert isinstance(expected[field], list)
        assert all(isinstance(value, str) and value.strip() for value in expected[field])
    if expected["has_point"] is True:
        assert expected["point_ok"], "A human-approved point needs a positive example"
    if expected["has_point"] is False:
        assert not expected["point_ok"], "No-point gold must not carry positive points"
    rating = expected["human_flavor"]
    assert rating is None or (type(rating) is int and 1 <= rating <= 5)
