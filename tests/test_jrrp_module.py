import math
from collections import Counter
from datetime import datetime

import pytest

from qq_hermes_bridge import jrrp


FIXED_NOW = datetime(2026, 6, 2, 21, 5, 25)
FIXED_SEED = "2026060221052544866989"


def build_reply_with_results(results, *, user_id=44866989, state=None):
    state = state if state is not None else {}

    def save_state(next_state):
        state.clear()
        state.update(next_state)

    reply, first_draw = jrrp.build_jrrp_reply(
        user_id,
        "曲",
        FIXED_NOW,
        load_state_fn=lambda: dict(state),
        save_state_fn=save_state,
        load_results_fn=lambda: results,
    )
    return reply, first_draw, state


@pytest.mark.parametrize(
    ("score", "expected_name"),
    [
        (0, "大凶"),
        (4, "大凶"),
        (5, "凶"),
        (19, "凶"),
        (20, "小凶"),
        (39, "小凶"),
        (40, "平"),
        (59, "平"),
        (60, "小吉"),
        (74, "小吉"),
        (75, "中吉"),
        (89, "中吉"),
        (90, "大吉"),
        (99, "大吉"),
        (100, "天选之人"),
    ],
)
def test_level_for_score_uses_builtin_default_boundaries(score, expected_name):
    assert jrrp.level_for_score({}, score)["name"] == expected_name


def test_level_for_score_invalid_custom_results_fall_back_to_builtin_defaults():
    invalid_results = [
        {"levels": "not a list"},
        {"levels": []},
        {"levels": [None]},
        {"levels": [{"name": "broken"}]},
        {"levels": [{"min": 0, "max": 100}]},
        {"levels": [{"name": "broken", "min": "bad", "max": 100}]},
        {"levels": [{"name": "broken", "min": 90, "max": "bad"}]},
        {"levels": [{"name": "broken", "min": 100, "max": 90}]},
    ]

    for results in invalid_results:
        assert jrrp.level_for_score(results, 100)["name"] == "天选之人"
        assert jrrp.level_for_score(results, 3)["name"] == "大凶"


def test_level_for_score_custom_levels_override_when_matching():
    results = {
        "levels": [
            {"name": "自定义低分", "min": 0, "max": 50, "faces": ["low"], "comments": ["low comment"]},
            {"name": "自定义高分", "min": 51, "max": 100, "faces": ["high"], "comments": ["high comment"]},
        ]
    }

    assert jrrp.level_for_score(results, 40)["name"] == "自定义低分"
    assert jrrp.level_for_score(results, 90)["name"] == "自定义高分"


def test_level_for_score_custom_levels_fall_back_when_no_custom_match():
    results = {"levels": [{"name": "自定义小段", "min": 10, "max": 12}]}

    assert jrrp.level_for_score(results, 100)["name"] == "天选之人"
    assert jrrp.level_for_score(results, 0)["name"] == "大凶"


def test_default_levels_include_yunshi_entries():
    for level in jrrp.DEFAULT_RESULTS["levels"]:
        entries = level.get("entries")
        assert isinstance(entries, list)
        assert entries
        for entry in entries:
            assert isinstance(entry, dict)
            for key in ["face", "comment", "fortune", "yi", "ji"]:
                assert str(entry.get(key) or "").strip()



def test_score_for_seed_is_deterministic_integer_in_range():
    score = jrrp.score_for_seed(FIXED_SEED)

    assert isinstance(score, int)
    assert 0 <= score <= 100
    assert score == jrrp.score_for_seed(FIXED_SEED)


def test_score_for_seed_uses_asymmetric_gaussian_mixture_shape():
    def density(score):
        total = 0.0
        for weight, mean, stdev in jrrp.JRRP_SCORE_COMPONENTS:
            total += weight * math.exp(-((score - mean) ** 2) / (2 * stdev**2)) / stdev
        return total

    scores = list(range(101))
    mode = max(scores, key=density)

    assert mode == 75
    assert all(density(score) <= density(score + 1) for score in range(75))
    assert all(density(score) >= density(score + 1) for score in range(75, 100))
    assert density(50) > density(100)
    assert density(0) < density(50) < density(75)
    assert density(75) > density(90) > density(100)


def test_score_for_seed_distribution_keeps_100_rare_without_clamping_pileup():
    scores = [jrrp.score_for_seed(f"shape:{idx}") for idx in range(20_000)]
    counts = Counter(scores)
    mode = max(counts, key=counts.get)

    assert 70 <= mode <= 80
    assert counts[100] < counts[95] < counts[90] < counts[80]
    assert counts[100] < len(scores) * 0.002
    assert sum(counts[score] for score in range(0, 40)) > sum(counts[score] for score in range(90, 101))


def test_build_jrrp_reply_includes_default_fortune_once_per_day():
    state = {}

    reply, first_draw, saved_state = build_reply_with_results({}, state=state)

    assert first_draw is True
    assert reply.startswith("@曲 今日人品：")
    assert "/100" in reply
    assert "判定：" in reply
    assert "评语：" in reply
    assert "签文：" in reply
    assert "宜：" in reply
    assert "｜忌：" in reply
    assert "种子" not in reply
    assert FIXED_SEED not in reply
    assert saved_state

    second_reply, second_first_draw, _ = build_reply_with_results({}, state=state)

    assert second_first_draw is False
    assert second_reply == "你今日已经抽过了"


def test_build_jrrp_reply_uses_custom_entries_as_matched_templates():
    results = {
        "levels": [
            {
                "name": "自定义",
                "min": 0,
                "max": 100,
                "entries": [
                    {
                        "face": "entry-face",
                        "comment": "entry comment",
                        "fortune": "entry fortune",
                        "yi": "entry yi",
                        "ji": "entry ji",
                    }
                ],
            }
        ]
    }

    reply, first_draw, _ = build_reply_with_results(results)

    assert first_draw is True
    assert "判定：自定义 entry-face" in reply
    assert "评语：entry comment" in reply
    assert "签文：entry fortune" in reply
    assert "宜：entry yi｜忌：entry ji" in reply


def test_build_jrrp_reply_uses_legacy_custom_fortunes_when_present():
    results = {
        "levels": [
            {
                "name": "自定义",
                "min": 0,
                "max": 100,
                "faces": ["face"],
                "comments": ["custom comment"],
                "fortunes": ["custom fortune"],
            }
        ]
    }

    reply, first_draw, _ = build_reply_with_results(results)

    assert first_draw is True
    assert "判定：自定义 face" in reply
    assert "custom comment" in reply
    assert "签文：custom fortune" in reply


def test_build_jrrp_reply_allows_custom_levels_without_fortunes():
    results = {
        "levels": [
            {
                "name": "自定义",
                "min": 0,
                "max": 100,
                "faces": ["face"],
                "comments": ["custom comment"],
            }
        ]
    }

    reply, first_draw, _ = build_reply_with_results(results)

    assert first_draw is True
    assert "判定：自定义 face" in reply
    assert "custom comment" in reply
    assert "签文：" not in reply


def test_build_jrrp_reply_ignores_malformed_custom_fortunes():
    results = {
        "levels": [
            {
                "name": "自定义",
                "min": 0,
                "max": 100,
                "faces": ["face"],
                "comments": ["custom comment"],
                "fortunes": "bad",
            }
        ]
    }

    reply, first_draw, _ = build_reply_with_results(results)

    assert first_draw is True
    assert "判定：自定义 face" in reply
    assert "custom comment" in reply
    assert "签文：" not in reply
