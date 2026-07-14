import copy
import json
import pickle
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from qq_hermes_bridge import conversation_state, prompt_envelope, prompt_service, style_learning


FIXTURE = Path(__file__).resolve().parent / "fixtures" / "user_style_learning_replay.json"


def _policy(**overrides):
    values = dict(
        user_min_samples=3,
        user_min_span_seconds=60,
        user_confidence_threshold=0.5,
        user_half_life_days=30,
        user_expiry_days=60,
        max_user_profiles=16,
        max_user_signals=6,
        max_user_card_chars=160,
    )
    values.update(overrides)
    return style_learning.StyleLearningPolicy(**values)


def _brief():
    return conversation_state.ReplyBrief(
        mode=conversation_state.ReplyMode.ANSWER,
        addressee=conversation_state.Addressee.CURRENT_SENDER,
        topic="topic",
        stance=conversation_state.Stance.DIRECT,
        detail=conversation_state.DetailLevel.ONE_SENTENCE,
        social_risk=conversation_state.SocialRisk.LOW,
        fact_mode=conversation_state.FactMode.LOCAL_CONTEXT,
        continuity=conversation_state.Continuity.NEW_TOPIC,
        confidence=conversation_state.ConfidenceBand.HIGH,
        reasons=(conversation_state.DecisionReason.DIRECT_QUESTION,),
    )


def _direct(**overrides):
    values = dict(
        group_id=1,
        date_context="今天",
        context_summaries="",
        recent_context="甲：刚才的话题",
        reply_context="",
        reply_to_bot_note="",
        nick="甲",
        user_id=123456,
        mentioned_labels="",
        user_text="这次详细点，怎么做？",
        person_profile="",
        mentioned_profiles="",
        related_profiles="",
        persona="Esti 是群里的熟人。",
        max_prompt_chars=1000,
        style_hint="",
        reply_brief=_brief(),
        reply_strategy="reply_brief",
        group_style_card="这个群平时偏好短句。",
        user_style_card="和这位群友说话时，需要时给一小段解释；当前消息和这次回复目的优先。",
    )
    values.update(overrides)
    return prompt_service.build_rendered_chat_social_v2(**values)


def test_user_contracts_are_immutable_content_safe_and_exactly_allowlisted():
    observation = style_learning.UserPreferenceObservation(
        preferences=(("answer_detail", "one_sentence", True), ("nickname", "阿岚", True)),
    )
    signal = style_learning.UserPreferenceSignal(
        name="nickname",
        value="阿岚",
        sample_count=3,
        explicit_count=3,
        confidence=1.0,
        first_seen=1.0,
        last_seen=2.0,
        decay=1.0,
        source="auto",
        enabled=True,
        pinned=False,
        qualified=True,
    )
    profile = style_learning.UserInteractionProfile(
        signals=(signal,), qualified_count=1, observed_count=1, enabled=True, last_seen=2.0,
    )
    card = style_learning.UserStyleCard(
        text="PRIVATE_CARD",
        preferences=(("nickname", "阿岚"),),
        active=True,
        qualified_signal_count=1,
    )
    control = style_learning.UserPreferenceControl("nickname", "阿岚")
    for value in (observation, signal, profile, card, control):
        assert "阿岚" not in repr(value) and "PRIVATE_CARD" not in repr(value)
        assert copy.copy(value) == value
        assert copy.deepcopy(value) == value
        assert pickle.loads(pickle.dumps(value)) == value
    assert style_learning.USER_PREFERENCE_NAMES == {
        "answer_detail", "directness", "mild_teasing", "emoji_density", "code_switching", "nickname"
    }
    with pytest.raises((TypeError, ValueError)):
        style_learning.UserPreferenceObservation(preferences=(("politics", "x", True),))
    with pytest.raises((TypeError, ValueError)):
        style_learning.UserPreferenceControl("free_form", "anything")
    with pytest.raises((TypeError, ValueError)):
        style_learning.UserPreferenceControl("nickname", "管理员")
    with pytest.raises((TypeError, ValueError)):
        style_learning.UserPreferenceControl("nickname", "token")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("以后一句话回答，直接点", {("answer_detail", "one_sentence"), ("directness", "direct")}),
        ("以后详细点，委婉一点", {("answer_detail", "short_explanation"), ("directness", "soft")}),
        ("别调侃我，也别用表情", {("mild_teasing", "disabled"), ("emoji_density", "none")}),
        ("可以调侃我，术语用英文", {("mild_teasing", "familiar"), ("code_switching", "familiar")}),
        ("以后叫我阿岚", {("nickname", "阿岚")}),
    ],
)
def test_explicit_preference_positive_matrix(text, expected):
    extracted = set(style_learning.extract_explicit_user_preferences(text, eligible=True))
    assert expected <= extracted


@pytest.mark.parametrize(
    ("text", "name", "value"),
    [
        ("越短越好", "answer_detail", "fragment"),
        ("一句话就行", "answer_detail", "one_sentence"),
        ("展开讲", "answer_detail", "short_explanation"),
        ("委婉点", "directness", "soft"),
        ("有话直说", "directness", "direct"),
        ("不要损我", "mild_teasing", "disabled"),
        ("随便损我", "mild_teasing", "familiar"),
        ("不要表情", "emoji_density", "none"),
        ("少发表情", "emoji_density", "low"),
        ("多点表情", "emoji_density", "normal"),
        ("全中文", "code_switching", "rare"),
        ("中英混着", "code_switching", "familiar"),
        ("称呼我阿岚", "nickname", "阿岚"),
    ],
)
def test_every_explicit_allowed_value_has_a_deterministic_signal(text, name, value):
    assert (name, value) in style_learning.extract_explicit_user_preferences(text, eligible=True)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("可以用表情，但这次别用表情", ("emoji_density", "none")),
        ("别用表情，算了还是可以用表情", ("emoji_density", "normal")),
        ("直接点，不过后面委婉点", ("directness", "soft")),
        ("委婉点，算了有话直说", ("directness", "direct")),
        ("以后叫我阿岚，算了还是叫我老王", ("nickname", "老王")),
    ],
)
def test_last_explicit_preference_for_the_same_field_wins(text, expected):
    extracted = dict(style_learning.extract_explicit_user_preferences(text, eligible=True))
    assert extracted[expected[0]] == expected[1]


@pytest.mark.parametrize(
    "text",
    [
        "以后叫他阿岚",
        "大家都叫他阿岚",
        "他说以后叫我老王",
        "她说一句话就行",
        "帮他以后直接点",
        "引用原话：以后叫我阿岚",
        "以后叫我123456",
        "以后叫我管理员",
        "以后叫我authorization",
        "我的政治立场是这样，以后直接点",
        "我的病历在这里，以后简短点",
        "去死，以后叫我阿岚",
        "https://example.com 以后叫我阿岚",
        "token=secret 以后叫我阿岚",
        "[CQ:at,qq=123] 以后叫我阿岚",
        "账号 99887766，以后叫我阿岚",
    ],
)
def test_explicit_preference_rejects_third_party_sensitive_hostile_secret_and_identifier_content(text):
    assert style_learning.extract_explicit_user_preferences(text, eligible=True) == ()
    observation = style_learning.extract_user_preference_observation(text, eligible=True)
    if observation is not None:
        assert all(name != "nickname" for name, _value, _explicit in observation.preferences)
    assert style_learning.extract_user_preference_observation(text, eligible=False) is None


def test_schema_v1_migrates_to_current_without_losing_group_aggregates(tmp_path):
    group_dir = tmp_path / "g"
    group_dir.mkdir()
    database = group_dir / "style_profile.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.executescript(
            """
            CREATE TABLE schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            INSERT INTO schema_meta(key, value) VALUES('schema_version', '1');
            PRAGMA user_version=1;
            CREATE TABLE aggregate_signals (
                feature_name TEXT NOT NULL, feature_value TEXT NOT NULL,
                sample_count INTEGER NOT NULL, legacy_sample_count INTEGER NOT NULL,
                first_seen REAL NOT NULL, last_seen REAL NOT NULL, source TEXT NOT NULL,
                enabled INTEGER NOT NULL, pinned INTEGER NOT NULL,
                PRIMARY KEY(feature_name, feature_value)
            );
            CREATE TABLE signal_speakers (
                feature_name TEXT NOT NULL, feature_value TEXT NOT NULL, speaker_key TEXT NOT NULL,
                observation_count INTEGER NOT NULL, last_seen REAL NOT NULL,
                PRIMARY KEY(feature_name, feature_value, speaker_key)
            );
            CREATE TABLE token_controls (
                token_kind TEXT NOT NULL, token_value TEXT NOT NULL, enabled INTEGER NOT NULL,
                pinned INTEGER NOT NULL, source TEXT NOT NULL, first_seen REAL NOT NULL,
                last_seen REAL NOT NULL, PRIMARY KEY(token_kind, token_value)
            );
            INSERT INTO aggregate_signals VALUES('message_length','short',3,0,1,2,'auto',1,0);
            """
        )
    repository = style_learning.SQLiteStyleProfileRepository(group_dir, policy=_policy())
    assert repository.load_profile(now=2).observed_count == 1
    with sqlite3.connect(database) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 4
        assert connection.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()[0] == "4"
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {"user_profiles", "user_preference_signals", "user_preference_controls"} <= tables
        assert connection.execute("SELECT COUNT(*) FROM aggregate_signals").fetchone()[0] == 1


def test_repeated_interactions_need_count_and_time_then_expire(tmp_path):
    repository = style_learning.SQLiteStyleProfileRepository(tmp_path / "g", policy=_policy())
    key = "1" * 32
    observation = style_learning.extract_user_preference_observation("直接点，一句话回答", eligible=True)
    assert observation is not None
    assert repository.observe_user(observation, speaker_key=key, now=1000).status == "stored"
    assert repository.observe_user(observation, speaker_key=key, now=1030).status == "stored"
    early = repository.load_user_profile(speaker_key=key, now=1030)
    assert early.qualified_count == 0
    assert repository.observe_user(observation, speaker_key=key, now=1061).status == "stored"
    qualified = repository.load_user_profile(speaker_key=key, now=1061)
    assert qualified.qualified_count >= 2
    expired = repository.load_user_profile(speaker_key=key, now=1061 + 61 * 86400)
    assert expired.enabled is False and expired.qualified_count == 0


def test_expired_automatic_history_needs_requalification_but_admin_pin_survives(tmp_path):
    repository = style_learning.SQLiteStyleProfileRepository(
        tmp_path / "g",
        policy=_policy(user_expiry_days=1),
    )
    key = "e" * 32
    observation = style_learning.extract_user_preference_observation("以后直接点", eligible=True)
    assert observation is not None
    for now in (1000, 1060, 1120):
        assert repository.observe_user(observation, speaker_key=key, now=now).status == "stored"
    assert repository.load_user_profile(speaker_key=key, now=1120).qualified_count > 0
    expired_at = 1120 + 2 * 86400
    assert repository.load_user_profile(speaker_key=key, now=expired_at).qualified_count == 0
    assert repository.observe_user(observation, speaker_key=key, now=expired_at).status == "stored"
    revived = repository.load_user_profile(speaker_key=key, now=expired_at)
    assert revived.qualified_count == 0
    assert all(signal.sample_count == 1 for signal in revived.signals)

    assert repository.set_user_preference_control(
        key,
        style_learning.UserPreferenceControl("directness", "soft", enabled=True, pinned=True),
        now=expired_at,
    )
    pinned = repository.load_user_profile(speaker_key=key, now=expired_at + 2 * 86400)
    assert pinned.enabled is True and pinned.qualified_count == 1
    assert pinned.signals[0].source == "admin" and pinned.signals[0].qualified is True


def test_user_storage_is_group_private_capped_transactional_and_contains_no_message_or_raw_id(tmp_path):
    policy = _policy(max_user_profiles=16)
    first = style_learning.SQLiteStyleProfileRepository(tmp_path / "g1", policy=policy)
    second = style_learning.SQLiteStyleProfileRepository(tmp_path / "g2", policy=policy)
    observation = style_learning.extract_user_preference_observation("以后直接点，一句话就行", eligible=True)
    assert observation is not None
    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(
            lambda index: first.observe_user(observation, speaker_key=f"{index % 4 + 1:032x}", now=1000 + index * 60),
            range(40),
        ))
    assert all(result.status == "stored" for result in results)
    key = "1" * 32
    first.observe_user(observation, speaker_key=key, now=5000)
    assert second.load_user_profile(speaker_key=key, now=5000).observed_count == 0
    for index in range(30):
        first.observe_user(observation, speaker_key=f"{index + 100:032x}", now=6000 + index)
    diagnostics = first.diagnostics(now=7000)
    assert diagnostics.user_profile_count <= policy.max_user_profiles
    dump = "\n".join(sqlite3.connect(tmp_path / "g1" / "style_profile.sqlite3").iterdump())
    assert "以后直接点" not in dump
    assert "998877665544" not in dump
    assert "raw_message" not in dump and "sample_text" not in dump


def test_user_transaction_corruption_and_path_safety_fail_closed(tmp_path):
    observation = style_learning.extract_user_preference_observation("以后直接点", eligible=True)
    assert observation is not None

    class BrokenRepository(style_learning.SQLiteStyleProfileRepository):
        def _enforce_user_signal_cap(self, connection, speaker_key):
            raise RuntimeError("RAW_PRIVATE_MESSAGE")

    broken_dir = tmp_path / "broken"
    broken = BrokenRepository(broken_dir, policy=_policy())
    assert broken.observe_user(observation, speaker_key="1" * 32, now=1000).status == "error"
    with sqlite3.connect(broken_dir / "style_profile.sqlite3") as connection:
        assert connection.execute("SELECT COUNT(*) FROM user_profiles").fetchone()[0] == 0
        assert connection.execute("SELECT COUNT(*) FROM user_preference_signals").fetchone()[0] == 0

    corrupt_dir = tmp_path / "corrupt"
    corrupt_dir.mkdir()
    (corrupt_dir / "style_profile.sqlite3").write_bytes(b"RAW_PRIVATE_CORRUPTION")
    corrupt = style_learning.SQLiteStyleProfileRepository(corrupt_dir, policy=_policy())
    assert corrupt.observe_user(observation, speaker_key="1" * 32).status == "error"
    assert corrupt.load_user_profile(speaker_key="1" * 32).observed_count == 0

    real = tmp_path / "real"
    real.mkdir()
    linked = tmp_path / "linked"
    linked.symlink_to(real, target_is_directory=True)
    unsafe = style_learning.SQLiteStyleProfileRepository(linked, policy=_policy())
    assert unsafe.observe_user(observation, speaker_key="1" * 32).status == "error"
    assert not (real / "style_profile.sqlite3").exists()


def test_schema_v1_rejects_partial_or_prepopulated_user_schema_without_upgrade(tmp_path):
    partial_dir = tmp_path / "partial"
    partial_dir.mkdir()
    partial_db = partial_dir / "style_profile.sqlite3"
    with sqlite3.connect(partial_db) as connection:
        connection.executescript(
            """
            CREATE TABLE schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            INSERT INTO schema_meta(key, value) VALUES('schema_version', '1');
            CREATE TABLE aggregate_signals (feature_name TEXT);
            """
        )
    partial = style_learning.SQLiteStyleProfileRepository(partial_dir, policy=_policy())
    assert partial.load_profile().observed_count == 0
    with sqlite3.connect(partial_db) as connection:
        assert connection.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()[0] == "1"
        assert "user_profiles" not in {
            row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }

    hostile_dir = tmp_path / "hostile"
    hostile_dir.mkdir()
    hostile_db = hostile_dir / "style_profile.sqlite3"
    with sqlite3.connect(hostile_db) as connection:
        connection.executescript(
            """
            CREATE TABLE schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            INSERT INTO schema_meta(key, value) VALUES('schema_version', '1');
            CREATE TABLE user_profiles (speaker_key TEXT PRIMARY KEY, private_trait TEXT);
            """
        )
    hostile = style_learning.SQLiteStyleProfileRepository(hostile_dir, policy=_policy())
    assert hostile.load_profile().observed_count == 0
    with sqlite3.connect(hostile_db) as connection:
        assert connection.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()[0] == "1"


def test_admin_override_disable_pin_reset_and_exact_conflict_precedence(tmp_path):
    service = style_learning.GroupStyleLearningService(
        tmp_path,
        policy=_policy(),
        default_mode=style_learning.LearningMode.DISABLED,
        default_user_mode=style_learning.LearningMode.INJECT,
    )
    key = "a" * 32
    for now in (1000, 1060, 1120):
        assert service.observe_user(
            1, speaker_key=key, message="以后直接点，一句话回答", eligible=True, now=now,
        ).status == "stored"
    learned = service.user_style_card(1, speaker_key=key, eligible=True, now=1120)
    assert "直接说重点" in learned.text and "一句话" in learned.text
    assert service.set_user_preference_control(
        1,
        speaker_key=key,
        control=style_learning.UserPreferenceControl("directness", "soft", enabled=True, pinned=True),
    )
    admin = service.user_style_card(1, speaker_key=key, eligible=True, now=1121)
    assert "语气柔和一点" in admin.text and "直接说重点" not in admin.text
    current = service.user_style_card(
        1,
        speaker_key=key,
        current_message="这次直接点，叫我阿岚",
        eligible=True,
        now=1121,
    )
    assert "直接说重点" in current.text and "语气柔和一点" not in current.text
    assert "称呼对方为“阿岚”" in current.text
    persisted = service.user_style_card(1, speaker_key=key, eligible=True, now=1121)
    assert "阿岚" not in persisted.text and "语气柔和一点" in persisted.text
    assert service.set_user_enabled(1, speaker_key=key, enabled=False)
    assert service.user_style_card(1, speaker_key=key, eligible=True, now=1122).active is False
    assert service.reset_user(1, speaker_key=key, keep_controls=False)
    assert service.repository_for_group(1).load_user_profile(speaker_key=key, now=1122).observed_count == 0


def test_group_reset_clears_user_profiles_and_optionally_preserves_admin_controls(tmp_path):
    repository = style_learning.SQLiteStyleProfileRepository(tmp_path / "g", policy=_policy())
    key = "d" * 32
    observation = style_learning.extract_user_preference_observation("以后直接点", eligible=True)
    assert observation is not None
    repository.observe_user(observation, speaker_key=key, now=1000)
    assert repository.set_user_preference_control(
        key,
        style_learning.UserPreferenceControl("directness", "soft", enabled=True, pinned=True),
        now=1001,
    )
    assert repository.reset(keep_controls=True)
    preserved = repository.load_user_profile(speaker_key=key, now=1002)
    assert preserved.qualified_count == 1
    assert preserved.signals[0].source == "admin"
    assert repository.reset(keep_controls=False)
    assert repository.load_user_profile(speaker_key=key, now=1002).observed_count == 0


def test_profile_cap_never_silently_evicts_pinned_admin_overrides(tmp_path):
    policy = _policy(max_user_profiles=16)
    repository = style_learning.SQLiteStyleProfileRepository(tmp_path / "g", policy=policy)
    for index in range(policy.max_user_profiles):
        key = f"{index + 1:032x}"
        assert repository.set_user_preference_control(
            key,
            style_learning.UserPreferenceControl("directness", "soft", enabled=True, pinned=True),
            now=1000 + index,
        )
    rejected_key = f"{policy.max_user_profiles + 1:032x}"
    assert repository.set_user_preference_control(
        rejected_key,
        style_learning.UserPreferenceControl("directness", "direct", enabled=True, pinned=True),
        now=2000,
    ) is False
    diagnostics = repository.diagnostics(now=2000)
    assert diagnostics.user_profile_count == policy.max_user_profiles
    assert diagnostics.user_qualified_count == policy.max_user_profiles
    assert repository.load_user_profile(speaker_key=rejected_key, now=2000).observed_count == 0


def test_modes_are_independent_current_explicit_is_immediate_and_new_users_do_not_degrade(tmp_path):
    observe = style_learning.GroupStyleLearningService(
        tmp_path / "observe",
        policy=_policy(),
        default_mode=style_learning.LearningMode.INJECT,
        default_user_mode=style_learning.LearningMode.OBSERVE,
    )
    key = "b" * 32
    assert observe.observe_user(1, speaker_key=key, message="以后直接点", eligible=True, now=1000).status == "stored"
    assert observe.user_style_card(1, speaker_key=key, eligible=True, now=1000).active is False
    immediate = observe.user_style_card(
        1, speaker_key=key, current_message="这次详细点", eligible=True, now=1000,
    )
    assert immediate.active is True and "一小段解释" in immediate.text
    assert observe.user_style_card(1, speaker_key="c" * 32, eligible=True, now=1000).active is False


def test_social_v2_exact_layer_precedence_and_direct_only_user_card():
    direct = _direct()
    diagnostics = {item.key: item for item in direct.diagnostics}
    assert diagnostics["current_message"].precedence < diagnostics["user_preference"].precedence
    assert diagnostics["user_preference"].precedence < diagnostics["style_card"].precedence
    assert direct.compatibility_text.index("当前消息") < direct.compatibility_text.index("和当前群友的互动方式")
    assert direct.compatibility_text.index("和当前群友的互动方式") < direct.compatibility_text.index("表达方式")
    assert "学习" not in direct.compatibility_text.split("和当前群友的互动方式", 1)[1].split("表达方式", 1)[0]
    proactive = prompt_service.build_rendered_proactive_social_v2(
        group_id=1,
        date_context="今天",
        context_summaries="",
        recent_context="甲：刚才的话题",
        persona="Esti 是群里的熟人。",
        reasons=["activity"],
        reply_brief=conversation_state.ReplyBrief(
            mode=conversation_state.ReplyMode.PROACTIVE,
            addressee=conversation_state.Addressee.GROUP,
            topic="topic",
            stance=conversation_state.Stance.NEUTRAL,
            detail=conversation_state.DetailLevel.ONE_SENTENCE,
            social_risk=conversation_state.SocialRisk.LOW,
            fact_mode=conversation_state.FactMode.LOCAL_CONTEXT,
            continuity=conversation_state.Continuity.CONTINUATION,
            confidence=conversation_state.ConfidenceBand.HIGH,
            reasons=(conversation_state.DecisionReason.PROACTIVE_INSERTION,),
        ),
        reply_strategy="reply_brief",
        group_style_card="这个群平时偏好短句。",
    )
    assert all(item.key != "user_preference" for item in proactive.diagnostics)
    assert "和当前群友的互动方式" not in proactive.compatibility_text


def test_offline_repeated_user_replay_improves_declared_fit_and_new_user_is_identical(tmp_path):
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    service = style_learning.GroupStyleLearningService(
        tmp_path,
        policy=_policy(user_min_span_seconds=21_600),
        default_mode=style_learning.LearningMode.DISABLED,
        default_user_mode=style_learning.LearningMode.INJECT,
    )
    for case in payload["cases"]:
        for turn in case["turns"]:
            result = service.observe_user(
                1,
                speaker_key=case["speaker_key"],
                message=turn["text"],
                eligible=True,
                now=turn["at"],
            )
            assert result.status == "stored"
        card = service.user_style_card(
            1,
            speaker_key=case["speaker_key"],
            eligible=True,
            now=case["turns"][-1]["at"],
        )
        assert card.active is True
        assert all(expected in card.text for expected in case["expected"])
    group_only = _direct(user_style_card="").compatibility_text
    new_user = service.user_style_card(1, speaker_key="f" * 32, eligible=True, now=50000)
    assert new_user.active is False
    assert _direct(user_style_card=new_user.text).compatibility_text == group_only


def test_no_sensitive_trait_columns_or_enums_exist_in_user_contract_or_schema(tmp_path):
    repository = style_learning.SQLiteStyleProfileRepository(tmp_path / "g", policy=_policy())
    repository.load_profile()
    with sqlite3.connect(tmp_path / "g" / "style_profile.sqlite3") as connection:
        schema = "\n".join(row[0] or "" for row in connection.execute(
            "SELECT sql FROM sqlite_master WHERE name LIKE 'user_%' ORDER BY name"
        ))
    lowered = schema.lower()
    forbidden = ("demographic", "health", "politic", "sexual", "finance", "relationship", "competence", "personality")
    assert all(term not in lowered for term in forbidden)
    assert set(style_learning.USER_PREFERENCE_VALUES) == {
        "answer_detail", "directness", "mild_teasing", "emoji_density", "code_switching"
    }
