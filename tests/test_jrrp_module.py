import math
import random
from collections import Counter
from datetime import datetime

import pytest

from qq_hermes_bridge import jrrp


FIXED_NOW = datetime(2026, 6, 2, 21, 5, 25)
FIXED_SEED = "20260602:44866989"


def build_reply_with_results(results, *, user_id=44866989, state=None, now=FIXED_NOW):
    state = state if state is not None else {}

    def save_state(next_state):
        state.clear()
        state.update(next_state)

    reply, first_draw = jrrp.build_jrrp_reply(
        user_id,
        "曲",
        now,
        load_state_fn=lambda: dict(state),
        save_state_fn=save_state,
        load_results_fn=lambda: results,
    )
    return reply, first_draw, state


@pytest.mark.parametrize(
    ("score", "expected_name"),
    [
        (0, "凶"),
        (24, "凶"),
        (25, "小凶"),
        (44, "小凶"),
        (45, "平"),
        (59, "平"),
        (60, "小吉"),
        (74, "小吉"),
        (75, "中吉"),
        (89, "中吉"),
        (90, "大吉"),
        (100, "大吉"),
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
        assert jrrp.level_for_score(results, 100)["name"] == "大吉"
        assert jrrp.level_for_score(results, 3)["name"] == "凶"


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

    assert jrrp.level_for_score(results, 100)["name"] == "大吉"
    assert jrrp.level_for_score(results, 0)["name"] == "凶"


def test_default_levels_include_expanded_sign_library():
    for level in jrrp.DEFAULT_RESULTS["levels"]:
        assert level["签等"] == level["name"]
        assert level["签级"]
        for field in ("签题", "签诗", "解曰", "宜", "忌", "签语", "赠言"):
            assert len(level[field]) >= 5
        for field in ("签诗", "宜", "忌"):
            assert all(len(group) == 4 for group in level[field])
    assert len(jrrp.level_for_score({}, 90)["签题"]) == 10
    assert "紫气东来" in jrrp.level_for_score({}, 90)["签题"]
    assert len(jrrp.level_for_score({}, 0)["签诗"]) == 10
    assert len(jrrp.level_for_score({}, 0)["签语"]) == 10
    assert "韬光养晦，今日不宜远行。" in jrrp.level_for_score({}, 0)["签语"]



def test_score_for_seed_is_deterministic_integer_in_range():
    score = jrrp.score_for_seed(FIXED_SEED)

    assert isinstance(score, int)
    assert 0 <= score <= 100
    assert score == jrrp.score_for_seed(FIXED_SEED)


def test_score_probabilities_have_one_broad_peak_without_a_plateau():
    probabilities = jrrp.JRRP_SCORE_PROBABILITIES

    assert len(probabilities) == 101
    assert all(math.isfinite(p) and p > 0 for p in probabilities)
    assert sum(probabilities) == pytest.approx(1)
    mode = probabilities.index(max(probabilities))
    assert 70 <= mode <= 80
    assert all(probabilities[s] < probabilities[s + 1] for s in range(mode))
    assert all(probabilities[s] > probabilities[s + 1] for s in range(mode, 100))
    assert len(set(probabilities[70:81])) == 11
    # A gentle summit rather than a special center score or level platform.
    assert min(probabilities[70:81]) > .9 * max(probabilities)


def test_entire_probability_curve_changes_smoothly():
    probabilities = jrrp.JRRP_SCORE_PROBABILITIES
    # Bounds are probability units: 0.15 percentage points for adjacent scores,
    # and 0.02 points for changes in slope. Catch steps/shoulders anywhere.
    differences = [b - a for a, b in zip(probabilities, probabilities[1:])]
    assert max(abs(d) for d in differences) < .0015
    assert max(abs(b - a) for a, b in zip(differences, differences[1:])) < .0002


def test_75_is_the_balanced_midpoint():
    probabilities = jrrp.JRRP_SCORE_PROBABILITIES

    left = sum(probabilities[:75])
    right = sum(probabilities[76:])
    center = probabilities[75]
    assert left == pytest.approx(right, abs=1e-12)
    assert left + center / 2 == pytest.approx(.5, abs=1e-12)
    assert right + center / 2 == pytest.approx(.5, abs=1e-12)
    assert left < .5 < left + center


def test_endpoint_scores_remain_possible_without_clamping():
    probabilities = jrrp.JRRP_SCORE_PROBABILITIES

    # The user dropped numerical tail targets in favor of overall smoothness.
    assert 0 < probabilities[0] < probabilities[1] < probabilities[2]
    assert 0 < probabilities[100] < probabilities[99] < probabilities[98]


def test_sampler_maps_each_probability_interval_to_its_score(monkeypatch):
    # Exercise the actual seeded sampler with controlled uniform draws, including
    # both endpoints. This catches off-by-one scores and accidental uniform draws.
    rng = random.Random(0)
    monkeypatch.setattr(jrrp.random, "Random", lambda seed: rng)
    cumulative = 0.0
    for score, probability in enumerate(jrrp.JRRP_SCORE_PROBABILITIES):
        marker = cumulative + probability / 2
        monkeypatch.setattr(rng, "random", lambda: marker)
        assert jrrp.score_for_seed("synthetic") == score
        cumulative += probability
    monkeypatch.setattr(rng, "random", lambda: 0.0)
    assert jrrp.score_for_seed("synthetic") == 0
    monkeypatch.setattr(rng, "random", lambda: math.nextafter(1.0, 0.0))
    assert jrrp.score_for_seed("synthetic") == 100


def test_seeded_samples_follow_the_probability_table():
    sample_count = 100_000
    counts = Counter(jrrp.score_for_seed(f"shape:{idx}") for idx in range(sample_count))

    # Extremely rare outcomes need not occur in a finite sample. Their exact
    # sampling intervals are covered independently above.
    assert set(counts) <= set(range(101))
    for score, probability in enumerate(jrrp.JRRP_SCORE_PROBABILITIES):
        expected = sample_count * probability
        sigma = math.sqrt(sample_count * probability * (1 - probability))
        assert abs(counts[score] - expected) <= 6 * sigma
    half_left = sum(counts[s] for s in range(75)) + counts[75] / 2
    assert abs(half_left / sample_count - .5) < .01


def test_existing_daily_draw_is_not_recomputed_or_reopened(monkeypatch):
    state = {"sign-v2:20260602:44866989": {"score": 73, "seed": FIXED_SEED}}
    monkeypatch.setattr(jrrp, "score_for_seed", lambda _: pytest.fail("Do not redraw existing results"))
    reply, first_draw = jrrp.build_jrrp_reply(44866989, now=FIXED_NOW,
        load_state_fn=lambda: state,
        save_state_fn=lambda _: pytest.fail("Do not rewrite existing results"),
        load_results_fn=lambda: pytest.fail("No new sign to render"))
    assert reply == jrrp.ALREADY_DRAWN_REPLY and not first_draw
    assert state["sign-v2:20260602:44866989"]["score"] == 73


def test_build_jrrp_reply_uses_complete_sign_template_once_per_day():
    state = {}
    reply, first_draw, saved_state = build_reply_with_results({}, state=state)

    assert first_draw is True
    lines = reply.splitlines()
    score = saved_state["sign-v2:20260602:44866989"]["score"]
    level = jrrp.level_for_score({}, score)
    assert lines[0] == "【今日人品签】"
    assert lines[1] == f"第 {score:03d} 签 · {level['name']} · {level['签级']}"
    assert lines[2] == f"人品：{score}/100"
    assert lines[3].startswith("签题：")
    assert lines[4:6] == ["━━━━━━━━━━", "【签诗】"]
    assert len(lines) == 18
    assert lines[10] == "【解曰】"
    assert lines[12].startswith("【宜】") and lines[12].count("｜") == 3
    assert lines[13].startswith("【忌】") and lines[13].count("｜") == 3
    assert lines[14] == "【签语】"
    assert lines[16] == "━━━━━━━━━━"
    assert "种子" not in reply and FIXED_SEED not in reply

    second_reply, second_first_draw, _ = build_reply_with_results({}, state=state)
    assert second_first_draw is False
    assert second_reply == "今朝签已定，翌日卦重求"


def test_sign_draw_is_stable_for_same_user_and_day_even_at_different_times():
    morning, _, morning_state = build_reply_with_results(
        {}, now=datetime(2026, 6, 2, 8, 0, 0),
    )
    evening, _, evening_state = build_reply_with_results(
        {}, now=datetime(2026, 6, 2, 23, 59, 59),
    )
    assert morning == evening
    assert morning_state["sign-v2:20260602:44866989"]["seed"] == FIXED_SEED
    assert evening_state["sign-v2:20260602:44866989"]["seed"] == FIXED_SEED


def test_old_daily_draw_allows_one_new_sign_without_deleting_history():
    old_record = {"score": 50, "seed": "old"}
    state = {"20260602:44866989": old_record}

    first, first_draw, saved = build_reply_with_results({}, state=state)
    second, second_draw, saved = build_reply_with_results({}, state=state)

    assert first_draw and first.startswith("【今日人品签】")
    assert not second_draw and second == "今朝签已定，翌日卦重求"
    assert saved["20260602:44866989"] == old_record
    assert "sign-v2:20260602:44866989" in saved


@pytest.mark.parametrize(("score", "grade"), [
    (0, "下下签"), (24, "下下签"), (25, "中下签"), (44, "中下签"),
    (45, "中平签"), (59, "中平签"), (60, "中吉签"), (74, "中吉签"),
    (75, "上吉签"), (89, "上吉签"), (90, "上上签"), (100, "上上签"),
])
def test_score_boundaries_render_matching_grade(monkeypatch, score, grade):
    monkeypatch.setattr(jrrp, "score_for_seed", lambda seed: score)
    reply, first_draw, _ = build_reply_with_results({})
    assert first_draw
    assert f"第 {score:03d} 签" in reply
    assert grade in reply


def test_complete_custom_sign_level_can_override_bundled_wording():
    results = {"levels": [{
        "name": "自定义", "min": 0, "max": 100, "签级": "测试签",
        "签题": ["测试题"], "签诗": [["甲", "乙", "丙", "丁"]],
        "解曰": ["测试解"], "宜": [["一", "二", "三", "四"]],
        "忌": [["五", "六", "七", "八"]], "签语": ["测试语"], "赠言": ["测试赠言"],
    }]}
    reply, first_draw, _ = build_reply_with_results(results)
    assert first_draw
    assert "· 自定义 · 测试签" in reply
    assert "签题：测试题" in reply
    assert "【宜】一｜二｜三｜四" in reply
    assert reply.endswith("测试赠言")


def test_incomplete_legacy_custom_level_falls_back_to_complete_sign():
    results = {"levels": [{
        "name": "旧文案", "min": 0, "max": 100,
        "faces": ["face"], "comments": ["old comment"], "fortunes": ["old fortune"],
    }]}
    reply, first_draw, _ = build_reply_with_results(results)
    assert first_draw
    assert "旧文案" not in reply
    assert "old fortune" not in reply
    assert "【签诗】" in reply
