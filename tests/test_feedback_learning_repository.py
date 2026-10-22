import sqlite3
from concurrent.futures import ThreadPoolExecutor

from qq_hermes_bridge import style_learning


def key(char):
    return char * 32


def policy():
    return style_learning.StyleLearningPolicy(
        min_samples=2,
        min_distinct_speakers=2,
        confidence_threshold=0.5,
        user_min_samples=2,
        user_min_span_seconds=60,
        user_confidence_threshold=0.5,
    )


def feedback_policy(**overrides):
    values = {
        "repair_threshold": 3,
        "ambiguous_min_distinct_speakers": 4,
        "max_feedback_count": 100,
    }
    values.update(overrides)
    return style_learning.FeedbackPolicy(**values)


def observation():
    return style_learning.FeatureObservation((
        ("message_length", "short"),
        ("mild_teasing", "present"),
    ))


def trace(user_key=key("b")):
    return style_learning.StyleApplicationTrace(
        group_features=(("message_length", "short"),),
        user_preferences=(("directness", "direct"),),
        route="direct",
        user_key=user_key,
    )


def signal(kind, polarity, strength, rejected=()):
    return style_learning.FeedbackSignal(kind, polarity, strength, rejected)


POSITIVE = signal(
    style_learning.FeedbackSignalKind.EXPLICIT_APPROVAL,
    style_learning.FeedbackPolarity.POSITIVE,
    style_learning.FeedbackStrength.HIGH,
)
AMBIGUOUS = signal(
    style_learning.FeedbackSignalKind.AMBIGUOUS_ACTIVITY,
    style_learning.FeedbackPolarity.AMBIGUOUS,
    style_learning.FeedbackStrength.WEAK,
)
REPAIR = signal(
    style_learning.FeedbackSignalKind.NATURALNESS_REPAIR,
    style_learning.FeedbackPolarity.NEGATIVE,
    style_learning.FeedbackStrength.WEAK,
)


def prepare_group(repository):
    assert repository.observe(observation(), speaker_key=key("1"), now=100).status == "stored"
    assert repository.observe(observation(), speaker_key=key("2"), now=200).status == "stored"


def record(repository, event_key, speaker_key, current_signal, mode, *, now=300):
    return repository.record_feedback(
        event_key=event_key,
        speaker_key=speaker_key,
        user_key=speaker_key,
        signal=current_signal,
        updates=style_learning.aggregate_updates(current_signal, trace(speaker_key)),
        mode=mode,
        policy=feedback_policy(),
        now=now,
    )


def _create_v2_database(path):
    with sqlite3.connect(path) as connection:
        connection.executescript(
            """
            CREATE TABLE schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            INSERT INTO schema_meta VALUES('schema_version', '2');
            CREATE TABLE aggregate_signals (
              feature_name TEXT NOT NULL, feature_value TEXT NOT NULL, sample_count INTEGER NOT NULL,
              legacy_sample_count INTEGER NOT NULL, first_seen REAL NOT NULL, last_seen REAL NOT NULL,
              source TEXT NOT NULL, enabled INTEGER NOT NULL, pinned INTEGER NOT NULL,
              PRIMARY KEY(feature_name, feature_value));
            CREATE TABLE signal_speakers (
              feature_name TEXT NOT NULL, feature_value TEXT NOT NULL, speaker_key TEXT NOT NULL,
              observation_count INTEGER NOT NULL, last_seen REAL NOT NULL,
              PRIMARY KEY(feature_name, feature_value,speaker_key));
            CREATE TABLE token_controls (
              token_kind TEXT NOT NULL, token_value TEXT NOT NULL, enabled INTEGER NOT NULL,
              pinned INTEGER NOT NULL, source TEXT NOT NULL, first_seen REAL NOT NULL,
              last_seen REAL NOT NULL, PRIMARY KEY(token_kind,token_value));
            CREATE TABLE user_profiles (
              speaker_key TEXT PRIMARY KEY, first_seen REAL NOT NULL, last_seen REAL NOT NULL,
              interaction_count INTEGER NOT NULL, enabled INTEGER NOT NULL);
            CREATE TABLE user_preference_signals (
              speaker_key TEXT NOT NULL, preference_name TEXT NOT NULL, preference_value TEXT NOT NULL,
              sample_count INTEGER NOT NULL, explicit_count INTEGER NOT NULL, first_seen REAL NOT NULL,
              last_seen REAL NOT NULL, source TEXT NOT NULL, enabled INTEGER NOT NULL, pinned INTEGER NOT NULL,
              PRIMARY KEY(speaker_key,preference_name,preference_value));
            CREATE TABLE user_preference_controls (
              speaker_key TEXT NOT NULL, preference_name TEXT NOT NULL, preference_value TEXT NOT NULL,
              enabled INTEGER NOT NULL, pinned INTEGER NOT NULL, first_seen REAL NOT NULL,
              last_seen REAL NOT NULL, PRIMARY KEY(speaker_key,preference_name));
            INSERT INTO aggregate_signals VALUES('message_length','short',2,0,100,200,'auto',1,0);
            INSERT INTO signal_speakers VALUES('message_length','short','11111111111111111111111111111111',1,100);
            INSERT INTO signal_speakers VALUES('message_length','short','22222222222222222222222222222222',1,200);
            PRAGMA user_version=2;
            """
        )


def test_exact_v2_to_v3_migration_is_transactional_and_preserves_aggregates(tmp_path):
    group_dir = tmp_path / "group"
    group_dir.mkdir()
    database = group_dir / "style_profile.sqlite3"
    _create_v2_database(database)
    repository = style_learning.SQLiteStyleProfileRepository(group_dir, policy=policy())

    profile = repository.load_profile(now=200)
    assert profile.observed_count == 1
    with sqlite3.connect(database) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 4
        assert connection.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()[0] == "4"
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {"feedback_events", "feedback_aggregates", "feedback_speakers"} <= tables
        assert connection.execute("SELECT sample_count FROM aggregate_signals").fetchone()[0] == 2


def test_v2_with_partial_prepopulated_feedback_schema_fails_without_advancing(tmp_path):
    group_dir = tmp_path / "group"
    group_dir.mkdir()
    database = group_dir / "style_profile.sqlite3"
    _create_v2_database(database)
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE feedback_events (event_key TEXT PRIMARY KEY)")
    repository = style_learning.SQLiteStyleProfileRepository(group_dir, policy=policy())
    assert repository.load_profile(now=200).observed_count == 0
    with sqlite3.connect(database) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 2
        assert connection.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()[0] == "2"


def test_schema_rejects_meta_pragma_mismatch_and_unknown_extra_table(tmp_path):
    mismatch_dir = tmp_path / "mismatch"
    mismatch_dir.mkdir()
    mismatch_db = mismatch_dir / "style_profile.sqlite3"
    _create_v2_database(mismatch_db)
    with sqlite3.connect(mismatch_db) as connection:
        connection.execute("PRAGMA user_version=1")
    mismatch = style_learning.SQLiteStyleProfileRepository(mismatch_dir, policy=policy())
    assert mismatch.load_profile(now=200).observed_count == 0
    with sqlite3.connect(mismatch_db) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 1
        assert connection.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()[0] == "2"

    extra_dir = tmp_path / "extra"
    extra_dir.mkdir()
    extra_db = extra_dir / "style_profile.sqlite3"
    _create_v2_database(extra_db)
    with sqlite3.connect(extra_db) as connection:
        connection.execute("CREATE TABLE private_messages(raw_text TEXT)")
    extra = style_learning.SQLiteStyleProfileRepository(extra_dir, policy=policy())
    assert extra.load_profile(now=200).observed_count == 0
    with sqlite3.connect(extra_db) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 2
        assert "feedback_events" not in {
            row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }

    meta_dir = tmp_path / "meta"
    meta_dir.mkdir()
    meta_db = meta_dir / "style_profile.sqlite3"
    _create_v2_database(meta_db)
    with sqlite3.connect(meta_db) as connection:
        connection.execute("INSERT INTO schema_meta(key, value) VALUES('private_note', 'PRIVATE MESSAGE')")
    meta = style_learning.SQLiteStyleProfileRepository(meta_dir, policy=policy())
    assert meta.load_profile(now=200).observed_count == 0
    assert b"feedback_events" not in meta_db.read_bytes()


def test_observe_records_feedback_without_changing_profile_then_apply_reinforces(tmp_path):
    repository = style_learning.SQLiteStyleProfileRepository(tmp_path / "group", policy=policy())
    prepare_group(repository)
    before = next(item for item in repository.load_profile(now=300).signals if item.name == "message_length")
    observed = record(repository, key("3"), key("4"), POSITIVE, style_learning.FeedbackMode.OBSERVE)
    after_observe = next(item for item in repository.load_profile(now=300).signals if item.name == "message_length")
    applied = record(repository, key("5"), key("4"), POSITIVE, style_learning.FeedbackMode.APPLY, now=400)
    after_apply = next(item for item in repository.load_profile(now=400).signals if item.name == "message_length")

    assert observed.status.value == "observed"
    assert after_observe.sample_count == before.sample_count
    assert applied.status.value == "applied"
    assert after_apply.sample_count == before.sample_count + 1
    diagnostics = repository.feedback_diagnostics()
    assert diagnostics["positive_count"] >= 2
    assert diagnostics["event_count"] == 2


def test_feedback_is_idempotent_and_concurrent_updates_are_bounded(tmp_path):
    repository = style_learning.SQLiteStyleProfileRepository(tmp_path / "group", policy=policy())
    prepare_group(repository)
    first = record(repository, key("3"), key("4"), POSITIVE, style_learning.FeedbackMode.OBSERVE)
    duplicate = record(repository, key("3"), key("4"), POSITIVE, style_learning.FeedbackMode.OBSERVE)
    assert first.status.value == "observed"
    assert duplicate.status.value == "ignored"

    event_keys = [f"{number:032x}" for number in range(10, 30)]
    with ThreadPoolExecutor(max_workers=6) as executor:
        results = list(executor.map(
            lambda item: record(repository, item, key("4"), POSITIVE, style_learning.FeedbackMode.OBSERVE),
            event_keys,
        ))
    assert all(result.status.value in {"observed", "busy"} for result in results)
    assert repository.feedback_diagnostics()["event_count"] <= feedback_policy().max_feedback_count


def test_repeated_repair_only_changes_profile_at_threshold(tmp_path):
    repository = style_learning.SQLiteStyleProfileRepository(tmp_path / "group", policy=policy())
    prepare_group(repository)
    base = next(item for item in repository.load_profile(now=300).signals if item.name == "message_length")
    one = record(repository, key("3"), key("4"), REPAIR, style_learning.FeedbackMode.APPLY)
    two = record(repository, key("5"), key("4"), REPAIR, style_learning.FeedbackMode.APPLY)
    unchanged = next(item for item in repository.load_profile(now=300).signals if item.name == "message_length")
    three = record(repository, key("6"), key("4"), REPAIR, style_learning.FeedbackMode.APPLY)
    changed = next(item for item in repository.load_profile(now=300).signals if item.name == "message_length")
    assert one.status.value == "repair_tracked"
    assert two.applied_count == 0
    assert unchanged.sample_count == base.sample_count
    assert three.status.value == "applied"
    assert changed.sample_count == base.sample_count - 1


def test_ambiguous_feedback_needs_independent_speakers_and_never_qualifies_alone(tmp_path):
    repository = style_learning.SQLiteStyleProfileRepository(tmp_path / "group", policy=policy())
    prepare_group(repository)
    base = next(item for item in repository.load_profile(now=300).signals if item.name == "message_length")
    for index, speaker in enumerate(("3", "4", "5"), start=10):
        result = record(
            repository, f"{index:032x}", key(speaker), AMBIGUOUS,
            style_learning.FeedbackMode.APPLY, now=300 + index,
        )
        assert result.applied_count == 0
    still = next(item for item in repository.load_profile(now=400).signals if item.name == "message_length")
    fourth = record(repository, key("6"), key("6"), AMBIGUOUS, style_learning.FeedbackMode.APPLY, now=500)
    after = next(item for item in repository.load_profile(now=500).signals if item.name == "message_length")
    assert still.sample_count == base.sample_count
    assert fourth.status.value == "applied"
    assert after.sample_count == base.sample_count + 1


def test_ambiguous_or_positive_feedback_cannot_qualify_an_unqualified_target(tmp_path):
    repository = style_learning.SQLiteStyleProfileRepository(tmp_path / "group", policy=policy())
    single_speaker = style_learning.FeatureObservation((("humor", "present"),))
    assert repository.observe(single_speaker, speaker_key=key("1"), now=100).status == "stored"
    assert repository.observe(single_speaker, speaker_key=key("1"), now=200).status == "stored"
    before = next(item for item in repository.load_profile(now=200).signals if item.name == "humor")
    assert before.qualified is False

    def record_humor(event_key, speaker_key, current_signal, now):
        current_trace = style_learning.StyleApplicationTrace(
            group_features=(("humor", "present"),),
            route="direct",
            user_key=speaker_key,
        )
        return repository.record_feedback(
            event_key=event_key,
            speaker_key=speaker_key,
            user_key=speaker_key,
            signal=current_signal,
            updates=style_learning.aggregate_updates(current_signal, current_trace),
            mode=style_learning.FeedbackMode.APPLY,
            policy=feedback_policy(),
            now=now,
        )

    for index, speaker in enumerate(("2", "3", "4", "5"), start=20):
        current = record_humor(f"{index:032x}", key(speaker), AMBIGUOUS, 300 + index)
        assert current.applied_count == 0
    positive = record_humor(key("9"), key("6"), POSITIVE, 400)
    after = next(item for item in repository.load_profile(now=400).signals if item.name == "humor")

    assert positive.applied_count == 0
    assert after.sample_count == before.sample_count
    assert after.qualified is False


def test_explicit_user_preference_rejection_disables_exact_automatic_signal_not_admin_pin(tmp_path):
    repository = style_learning.SQLiteStyleProfileRepository(tmp_path / "group", policy=policy())
    user_key = key("b")
    direct = style_learning.UserPreferenceObservation((("directness", "direct", True),))
    assert repository.observe_user(direct, speaker_key=user_key, now=100).status == "stored"
    assert repository.observe_user(direct, speaker_key=user_key, now=200).status == "stored"
    rejection = signal(
        style_learning.FeedbackSignalKind.PREFERENCE_REJECTION,
        style_learning.FeedbackPolarity.NEGATIVE,
        style_learning.FeedbackStrength.HIGH,
        ("directness",),
    )
    result = record(repository, key("3"), user_key, rejection, style_learning.FeedbackMode.APPLY, now=300)
    assert result.status.value == "applied"
    assert repository.load_user_profile(speaker_key=user_key, now=300).qualified_count == 0

    assert repository.set_user_preference_control(
        user_key,
        style_learning.UserPreferenceControl("directness", "soft", enabled=True, pinned=True),
        now=400,
    )
    record(repository, key("4"), user_key, rejection, style_learning.FeedbackMode.APPLY, now=500)
    profile = repository.load_user_profile(speaker_key=user_key, now=500)
    assert any(item.name == "directness" and item.pinned and item.enabled for item in profile.signals)


def test_feedback_database_contains_only_aggregate_enums_and_opaque_keys(tmp_path):
    repository = style_learning.SQLiteStyleProfileRepository(tmp_path / "group", policy=policy())
    prepare_group(repository)
    record(repository, key("3"), key("4"), POSITIVE, style_learning.FeedbackMode.OBSERVE)
    database = tmp_path / "group" / "style_profile.sqlite3"
    raw = database.read_bytes()
    for forbidden in (
        b"PRIVATE MESSAGE", b"nickname value", b"https://", b"prompt body", b"reply body",
    ):
        assert forbidden not in raw
    with sqlite3.connect(database) as connection:
        columns = {
            row[1]
            for table in ("feedback_events", "feedback_aggregates", "feedback_speakers")
            for row in connection.execute(f"PRAGMA table_info({table})")
        }
    assert not {"message", "reply", "prompt", "url", "topic", "nickname", "group_id", "user_id"} & columns


def test_repository_reconstructs_hostile_feedback_contracts_before_storage(tmp_path):
    repository = style_learning.SQLiteStyleProfileRepository(tmp_path / "group", policy=policy())
    prepare_group(repository)
    current_trace = trace(key("4"))
    updates = list(style_learning.aggregate_updates(POSITIVE, current_trace))
    object.__setattr__(updates[0], "feature_name", "PRIVATE MESSAGE")

    result = repository.record_feedback(
        event_key=key("3"),
        speaker_key=key("4"),
        user_key=key("4"),
        signal=POSITIVE,
        updates=tuple(updates),
        mode=style_learning.FeedbackMode.OBSERVE,
        policy=feedback_policy(),
        now=300,
    )

    assert result.status.value == "error"
    database = tmp_path / "group" / "style_profile.sqlite3"
    assert b"PRIVATE MESSAGE" not in database.read_bytes()


def test_repository_rejects_mismatched_signal_weights_and_duplicate_updates(tmp_path):
    repository = style_learning.SQLiteStyleProfileRepository(tmp_path / "group", policy=policy())
    prepare_group(repository)
    wrong = style_learning.AggregateFeedbackUpdate(
        style_learning.FeedbackTarget.GROUP,
        "message_length",
        "short",
        negative_weight=1.0,
    )
    mismatch = repository.record_feedback(
        event_key=key("3"), speaker_key=key("4"), user_key=key("4"),
        signal=POSITIVE, updates=(wrong,), mode=style_learning.FeedbackMode.OBSERVE,
        policy=feedback_policy(), now=300,
    )
    valid = style_learning.aggregate_updates(POSITIVE, trace(key("4")))[0]
    duplicate = repository.record_feedback(
        event_key=key("5"), speaker_key=key("4"), user_key=key("4"),
        signal=POSITIVE, updates=(valid, valid), mode=style_learning.FeedbackMode.OBSERVE,
        policy=feedback_policy(), now=300,
    )

    assert mismatch.status.value == "error"
    assert duplicate.status.value == "error"


def test_group_reset_removes_feedback_aggregates(tmp_path):
    repository = style_learning.SQLiteStyleProfileRepository(tmp_path / "group", policy=policy())
    prepare_group(repository)
    record(repository, key("3"), key("4"), POSITIVE, style_learning.FeedbackMode.OBSERVE)
    assert repository.feedback_diagnostics()["event_count"] == 1
    assert repository.reset()
    assert repository.feedback_diagnostics()["event_count"] == 0


def test_user_reset_removes_user_feedback_aggregate_and_repair_streak(tmp_path):
    repository = style_learning.SQLiteStyleProfileRepository(tmp_path / "group", policy=policy())
    user_key = key("b")
    direct = style_learning.UserPreferenceObservation((("directness", "direct", True),))
    repository.observe_user(direct, speaker_key=user_key, now=100)
    repository.observe_user(direct, speaker_key=user_key, now=200)
    record(repository, key("3"), user_key, REPAIR, style_learning.FeedbackMode.APPLY, now=300)
    database = tmp_path / "group" / "style_profile.sqlite3"
    with sqlite3.connect(database) as connection:
        assert connection.execute(
            "SELECT COUNT(*) FROM feedback_aggregates WHERE target='user' AND owner_key=?",
            (user_key,),
        ).fetchone()[0] > 0

    assert repository.reset_user(user_key)

    with sqlite3.connect(database) as connection:
        assert connection.execute(
            "SELECT COUNT(*) FROM feedback_aggregates WHERE target='user' AND owner_key=?",
            (user_key,),
        ).fetchone()[0] == 0


def test_feedback_mode_is_independent_and_group_override_is_exact(tmp_path):
    service = style_learning.GroupStyleLearningService(
        tmp_path,
        default_mode=style_learning.LearningMode.INJECT,
        default_user_mode=style_learning.LearningMode.INJECT,
        default_feedback_mode=style_learning.FeedbackMode.OBSERVE,
        group_feedback_modes={2: style_learning.FeedbackMode.APPLY, 3: style_learning.FeedbackMode.DISABLED},
    )
    assert service.feedback_mode_for_group(1) is style_learning.FeedbackMode.OBSERVE
    assert service.feedback_mode_for_group(2) is style_learning.FeedbackMode.OBSERVE
    assert service.feedback_mode_for_group(3) is style_learning.FeedbackMode.OBSERVE
    assert service.feedback_mode_for_group(0) is style_learning.FeedbackMode.DISABLED
    assert service.mode_for_group(3) is style_learning.LearningMode.INJECT
    assert service.user_mode_for_group(3) is style_learning.LearningMode.INJECT
