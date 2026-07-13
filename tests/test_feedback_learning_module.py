import copy
import pickle

import pytest

from qq_hermes_bridge import style_learning


KEY_A = "a" * 32
KEY_B = "b" * 32
KEY_C = "c" * 32
KEY_D = "d" * 32


def trace(*, user=True):
    return style_learning.StyleApplicationTrace(
        group_features=(("message_length", "short"), ("mild_teasing", "present")),
        user_preferences=(("directness", "direct"),) if user else (),
        session_bands=(("tempo", "rapid"), ("teasing_allowed", "yes")),
        route="direct",
        user_key=KEY_B,
    )


def event(**values):
    base = {
        "kind": style_learning.FeedbackEventKind.REPLY,
        "group_key": KEY_A,
        "speaker_key": KEY_B,
        "reply_key": KEY_C,
        "reply_to_bot": True,
        "same_topic": True,
    }
    base.update(values)
    return style_learning.CanonicalFeedbackEvent(**base)


@pytest.mark.parametrize(
    ("values", "kind", "polarity", "strength"),
    [
        ({"explicit_approval": True}, "explicit_approval", "positive", "high"),
        ({"positive_continuation": True}, "positive_continuation", "positive", "high"),
        ({"positive_quote": True}, "positive_quote", "positive", "high"),
        ({"explicit_correction": True}, "explicit_correction", "negative", "high"),
        ({"rejected_preferences": ("directness",)}, "preference_rejection", "negative", "high"),
        ({"laughter": True}, "ambiguous_laughter", "ambiguous", "weak"),
        ({"acknowledgement": True}, "ambiguous_acknowledgement", "ambiguous", "weak"),
        ({"immediate_followup": True}, "ambiguous_followup", "ambiguous", "weak"),
        ({"topic_change": True}, "ambiguous_topic_change", "ambiguous", "weak"),
        ({"continued_activity": True}, "ambiguous_activity", "ambiguous", "weak"),
        ({"silence": True}, "ambiguous_silence", "ambiguous", "weak"),
    ],
)
def test_feedback_classification_matrix(values, kind, polarity, strength):
    signal = style_learning.classify_feedback(event(**values))
    assert signal.kind.value == kind
    assert signal.polarity.value == polarity
    assert signal.strength.value == strength


def test_admin_delete_guard_and_precedence_are_fixed():
    admin = event(
        kind=style_learning.FeedbackEventKind.ADMIN,
        administrator=True,
        admin_disable=True,
        admin_reinforce=True,
        explicit_approval=True,
    )
    deleted = event(kind=style_learning.FeedbackEventKind.DELETE, deleted=True, speaker_key="")
    repair = event(
        kind=style_learning.FeedbackEventKind.GUARD,
        guard_action="retry",
        guard_reason="report_framing",
        speaker_key="",
    )
    assert style_learning.classify_feedback(admin).kind.value == "admin_disable"
    assert style_learning.classify_feedback(deleted).kind.value == "message_deletion"
    assert style_learning.classify_feedback(repair).kind.value == "naturalness_repair"


def test_unrelated_and_plain_immediate_followup_are_not_positive():
    unrelated = event(reply_key="", reply_to_bot=False, direct_to_bot=False, immediate_followup=True)
    plain = event(immediate_followup=True)
    assert style_learning.classify_feedback(unrelated).kind.value == "none"
    assert style_learning.classify_feedback(plain).kind.value == "ambiguous_followup"


def test_text_flags_are_transient_bounded_and_do_not_expose_hostile_values():
    flags = style_learning.text_feedback_flags("这样挺好，不过以后别调侃我，谢了")
    assert flags == {
        "explicit_approval": True,
        "explicit_correction": False,
        "positive_continuation": False,
        "rejected_preferences": ("mild_teasing",),
        "laughter": False,
        "acknowledgement": False,
    }
    assert style_learning.text_feedback_flags(object())["explicit_approval"] is False


@pytest.mark.parametrize(
    "text",
    [
        "应该是什么原因？",
        "有什么靠谱的显卡？",
        "这个工具有用吗？",
        "这个方案不错吗？",
    ],
)
def test_new_questions_do_not_forge_high_confidence_feedback(text):
    flags = style_learning.text_feedback_flags(text)
    assert flags["explicit_approval"] is False
    assert flags["explicit_correction"] is False
    assert flags["positive_continuation"] is False


def test_feedback_contract_repr_copy_pickle_are_content_safe():
    pending = style_learning.PendingInteraction(KEY_A, KEY_C, trace(), 10.0)
    rendered = repr((pending, pending.trace))
    assert KEY_A not in rendered
    assert KEY_B not in rendered
    assert KEY_C not in rendered
    assert "directness" not in rendered
    assert "short" not in rendered
    assert copy.copy(pending) == pending
    assert pickle.loads(pickle.dumps(pending)) == pending
    signal = style_learning.FeedbackSignal(
        style_learning.FeedbackSignalKind.PREFERENCE_REJECTION,
        style_learning.FeedbackPolarity.NEGATIVE,
        style_learning.FeedbackStrength.HIGH,
        ("directness",),
    )
    update = style_learning.aggregate_updates(signal, trace())[0]
    safe_repr = repr((event(rejected_preferences=("directness",)), signal, update))
    assert "directness" not in safe_repr
    assert "message_length" not in safe_repr
    assert "short" not in safe_repr


def test_aggregate_updates_target_only_applied_features_and_rejection_name():
    signal = style_learning.FeedbackSignal(
        style_learning.FeedbackSignalKind.PREFERENCE_REJECTION,
        style_learning.FeedbackPolarity.NEGATIVE,
        style_learning.FeedbackStrength.HIGH,
        ("directness",),
    )
    updates = style_learning.aggregate_updates(signal, trace())
    assert {(item.target.value, item.feature_name) for item in updates} == {("user", "directness")}
    assert all("feature_value" not in repr(item) for item in updates)


def test_pending_tracker_ttl_tie_capacity_isolation_clock_and_restart():
    now = [10.0]
    policy = style_learning.FeedbackPolicy(pending_ttl_seconds=5, max_pending=2)
    tracker = style_learning.PendingFeedbackTracker(policy, monotonic=lambda: now[0])
    first = style_learning.PendingInteraction(KEY_A, KEY_C, trace(), 10.0)
    second = style_learning.PendingInteraction(KEY_D, "e" * 32, trace(), 10.0)
    third = style_learning.PendingInteraction(KEY_A, "f" * 32, trace(), 10.0)
    assert tracker.add(first)
    assert tracker.add(second)
    assert tracker.add(third)
    assert tracker.match(group_key=KEY_A, reply_key=KEY_C) is None
    assert tracker.match(group_key=KEY_D, reply_key="e" * 32) == second
    assert tracker.match(group_key=KEY_A, speaker_key=KEY_B) == third
    assert tracker.match(group_key=KEY_D, reply_key="f" * 32) is None
    now[0] = 15.0
    assert tracker.match(group_key=KEY_A, reply_key="f" * 32) is None
    assert tracker.diagnostics()["expired_count"] == 2
    now[0] = 14.0
    assert tracker.add(first) is False
    assert tracker.diagnostics()["healthy"] is False
    assert style_learning.PendingFeedbackTracker(policy, monotonic=lambda: 20.0).diagnostics()["pending_count"] == 0
    with pytest.raises(TypeError):
        copy.copy(tracker)
    with pytest.raises(TypeError):
        pickle.dumps(tracker)


def test_pending_tracker_reconstructs_at_add_and_match_mutation_boundaries():
    tracker = style_learning.PendingFeedbackTracker(monotonic=lambda: 10.0)
    original = style_learning.PendingInteraction(KEY_A, KEY_C, trace(), 10.0)
    assert tracker.add(original)
    returned = tracker.match(group_key=KEY_A, reply_key=KEY_C)
    assert returned is not None
    object.__setattr__(returned.trace, "group_features", (("PRIVATE", "VALUE"),))

    again = tracker.match(group_key=KEY_A, reply_key=KEY_C)
    assert again is not None
    assert again.trace.group_features == trace().group_features

    forged = style_learning.PendingInteraction(KEY_A, KEY_D, trace(), 10.0)
    object.__setattr__(forged.trace, "user_preferences", (("PRIVATE", "VALUE"),))
    assert tracker.add(forged) is False


def test_bot_origin_ledger_holds_then_requires_independent_human_adoption():
    now = [0.0]
    policy = style_learning.FeedbackPolicy(
        bot_origin_window_seconds=10,
        echo_adoption_ttl_seconds=100,
        echo_min_distinct_speakers=2,
    )
    ledger = style_learning.BotOriginLedger(policy, monotonic=lambda: now[0])
    token = "e" * 32
    assert ledger.mark_bot_origin(KEY_A, (token,)) == 1
    assert ledger.mark_bot_origin(KEY_A, ("raw-token",)) == 0
    assert ledger.observe_human(KEY_A, KEY_B, token) == "held"
    now[0] = 11.0
    assert ledger.observe_human(KEY_A, KEY_B, token) == "held"
    assert ledger.observe_human(KEY_A, KEY_B, token) == "held"
    assert ledger.observe_human(KEY_A, KEY_D, token) == "adopted"
    assert ledger.observe_human("f" * 32, KEY_D, token) == "untracked"
    now[0] = 100.0
    assert ledger.observe_human(KEY_A, KEY_D, token) == "untracked"
    assert ledger.diagnostics()["expired_count"] == 1
