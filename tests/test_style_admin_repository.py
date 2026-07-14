import sqlite3

from qq_hermes_bridge import style_learning


def key(char="a"):
    return char * 32


def repository(tmp_path):
    policy = style_learning.StyleLearningPolicy(
        min_samples=2,
        min_distinct_speakers=2,
        confidence_threshold=.2,
        user_min_samples=2,
        user_min_span_seconds=60,
        user_confidence_threshold=.2,
    )
    return style_learning.SQLiteStyleProfileRepository(tmp_path / "group", policy=policy)


def prepare_group(repo):
    observation = style_learning.FeatureObservation((("message_length", "short"),))
    assert repo.observe(observation, speaker_key=key("a"), now=100).status == "stored"
    assert repo.observe(observation, speaker_key=key("b"), now=200).status == "stored"


def test_exact_v3_to_v4_migration_and_partial_admin_schema_rejection(tmp_path):
    seed = repository(tmp_path)
    prepare_group(seed)
    database = tmp_path / "group" / "style_profile.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.execute("DROP TABLE admin_modes")
        connection.execute("DROP TABLE admin_audit")
        connection.execute("DROP TABLE admin_snapshots")
        connection.execute("UPDATE schema_meta SET value='3' WHERE key='schema_version'")
        connection.execute("PRAGMA user_version=3")
    hostile_dir = tmp_path / "hostile" / "group"
    hostile_dir.mkdir(parents=True)
    hostile_db = hostile_dir / "style_profile.sqlite3"
    with sqlite3.connect(database) as source, sqlite3.connect(hostile_db) as target:
        source.backup(target)
        target.execute("CREATE TABLE admin_modes(target TEXT PRIMARY KEY, mode TEXT NOT NULL)")
    hostile = style_learning.SQLiteStyleProfileRepository(hostile_dir)
    assert hostile.load_profile().observed_count == 0
    with sqlite3.connect(hostile_db) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 3
        assert connection.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()[0] == "3"

    migrated = repository(tmp_path)
    assert migrated.load_profile(now=201).observed_count == 1
    with sqlite3.connect(database) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 4
        assert {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")} >= {
            "admin_modes", "admin_audit", "admin_snapshots",
        }

    bad_dir = tmp_path / "bad" / "group"
    bad_dir.mkdir(parents=True)
    bad_db = bad_dir / "style_profile.sqlite3"
    with sqlite3.connect(database) as source, sqlite3.connect(bad_db) as target:
        source.backup(target)
        target.execute("DROP TABLE admin_audit")
    bad = style_learning.SQLiteStyleProfileRepository(bad_dir)
    assert bad.load_profile().observed_count == 0
    with sqlite3.connect(bad_db) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 4


def test_admin_modes_features_audit_and_disable_precedence(tmp_path):
    repo = repository(tmp_path)
    prepare_group(repo)
    source = style_learning.AuthorizationSource.LOCAL
    assert repo.set_admin_mode(style_learning.AdminTarget.GROUP_MODE, style_learning.LearningMode.INJECT,
                               authorization_source=source) is style_learning.AdminResult.SUCCESS
    assert repo.admin_mode(style_learning.AdminTarget.GROUP_MODE, default=style_learning.LearningMode.OBSERVE) is style_learning.LearningMode.INJECT
    assert repo.mutate_group_feature(style_learning.AdminAction.PIN, "message_length", "short", step=1,
                                     authorization_source=source) is style_learning.AdminResult.SUCCESS
    assert repo.mutate_group_feature(style_learning.AdminAction.DISABLE, "message_length", "short", step=1,
                                     authorization_source=source) is style_learning.AdminResult.SUCCESS
    assert repo.mutate_group_feature(style_learning.AdminAction.PIN, "message_length", "short", step=1,
                                     authorization_source=source) is style_learning.AdminResult.CONFLICT
    signal = next(item for item in repo.load_profile(now=201).signals if item.name == "message_length")
    assert signal.enabled is False and signal.pinned is False and signal.qualified is False
    events = repo.audit_events()
    assert events and all(set(item.to_public()) == {
        "sequence", "action", "target", "result", "authorization_source", "changed", "delta_count", "day_bucket",
    } for item in events)


def test_export_restore_is_deterministic_and_keeps_runtime_keys_private(tmp_path):
    repo = repository(tmp_path)
    prepare_group(repo)
    source = style_learning.AuthorizationSource.TOKEN
    assert repo.mutate_group_feature(style_learning.AdminAction.PIN, "message_length", "short", step=1,
                                     authorization_source=source) is style_learning.AdminResult.SUCCESS
    observation = style_learning.UserPreferenceObservation((("directness", "direct", True),))
    repo.observe_user(observation, speaker_key=key("c"), now=100)
    repo.observe_user(observation, speaker_key=key("c"), now=200)
    assert repo.mutate_user_preference(style_learning.AdminAction.REINFORCE_USER, key("c"), "directness", "direct",
                                       authorization_source=source) is style_learning.AdminResult.SUCCESS
    export = repo.export_configuration(
        group_mode=style_learning.LearningMode.INJECT,
        user_mode=style_learning.LearningMode.OBSERVE,
        feedback_mode=style_learning.FeedbackMode.APPLY,
        authorization_source=source,
    )
    assert export is not None
    repeated = repo.export_configuration(
        group_mode=style_learning.LearningMode.INJECT,
        user_mode=style_learning.LearningMode.OBSERVE,
        feedback_mode=style_learning.FeedbackMode.APPLY,
        authorization_source=source,
    )
    assert repeated == export
    public = export.to_public()
    assert key("c") not in str(public)
    assert public["users"][0]["slot"] == "u1"
    repo.mutate_group_feature(style_learning.AdminAction.DISABLE, "message_length", "short", step=1,
                              authorization_source=source)
    assert repo.restore_configuration(export, authorization_source=source) is style_learning.AdminResult.SUCCESS
    signal = next(item for item in repo.load_profile(now=201).signals if item.name == "message_length")
    assert signal.enabled is True and signal.pinned is True
    with sqlite3.connect(tmp_path / "group" / "style_profile.sqlite3") as connection:
        assert connection.execute("SELECT COUNT(*) FROM admin_snapshots").fetchone()[0] >= 2
    other = style_learning.SQLiteStyleProfileRepository(tmp_path / "other")
    assert other.restore_configuration(export, authorization_source=source) is style_learning.AdminResult.NOT_FOUND


def test_restore_exactly_removes_later_disable_and_recreates_missing_control(tmp_path):
    repo = repository(tmp_path)
    prepare_group(repo)
    source = style_learning.AuthorizationSource.LOCAL
    clean = repo.export_configuration(
        group_mode=style_learning.LearningMode.INJECT,
        user_mode=style_learning.LearningMode.OBSERVE,
        feedback_mode=style_learning.FeedbackMode.OBSERVE,
        authorization_source=source,
    )
    assert clean is not None and clean.features == ()
    assert repo.mutate_group_feature(
        style_learning.AdminAction.DISABLE,
        "message_length",
        "short",
        authorization_source=source,
    ) is style_learning.AdminResult.SUCCESS
    assert repo.restore_configuration(clean, authorization_source=source) is style_learning.AdminResult.SUCCESS
    restored = next(item for item in repo.load_profile(now=201).signals if item.name == "message_length")
    assert restored.enabled is True and restored.pinned is False

    assert repo.mutate_group_feature(
        style_learning.AdminAction.PIN,
        "message_length",
        "short",
        authorization_source=source,
    ) is style_learning.AdminResult.SUCCESS
    pinned = repo.export_configuration(
        group_mode=style_learning.LearningMode.INJECT,
        user_mode=style_learning.LearningMode.OBSERVE,
        feedback_mode=style_learning.FeedbackMode.OBSERVE,
        authorization_source=source,
    )
    assert pinned is not None and pinned.features
    with sqlite3.connect(tmp_path / "group" / "style_profile.sqlite3") as connection:
        connection.execute(
            "DELETE FROM aggregate_signals WHERE feature_name='message_length' AND feature_value='short'"
        )
    assert repo.restore_configuration(pinned, authorization_source=source) is style_learning.AdminResult.SUCCESS
    recreated = next(item for item in repo.load_profile(now=201).signals if item.name == "message_length")
    assert recreated.enabled is True and recreated.pinned is True and recreated.qualified is True


def test_snapshot_retention_keeps_new_pre_restore_and_persona_variants_distinct(tmp_path):
    repo = repository(tmp_path)
    prepare_group(repo)
    source = style_learning.AuthorizationSource.LOCAL
    exports = []
    modes = (
        style_learning.LearningMode.DISABLED,
        style_learning.LearningMode.OBSERVE,
        style_learning.LearningMode.INJECT,
    )
    feedback_modes = (
        style_learning.FeedbackMode.DISABLED,
        style_learning.FeedbackMode.OBSERVE,
        style_learning.FeedbackMode.APPLY,
    )
    for index in range(8):
        exports.append(repo.export_configuration(
            group_mode=modes[index % 3],
            user_mode=modes[(index // 3) % 3],
            feedback_mode=feedback_modes[index % 3],
            authorization_source=source,
            now=100,
        ))
    latest = exports[-1]
    assert latest is not None
    assert repo.restore_configuration(latest, authorization_source=source, now=100) is style_learning.AdminResult.SUCCESS
    with sqlite3.connect(tmp_path / "group" / "style_profile.sqlite3") as connection:
        payloads = [row[0] for row in connection.execute("SELECT payload FROM admin_snapshots")]
        assert len(payloads) <= 8
        assert any('"kind":"pre_restore"' in payload for payload in payloads)

    without_persona = repo.export_configuration(
        group_mode=style_learning.LearningMode.OBSERVE,
        user_mode=style_learning.LearningMode.OBSERVE,
        feedback_mode=style_learning.FeedbackMode.OBSERVE,
        authorization_source=source,
        persona_configured=False,
    )
    with_persona = repo.export_configuration(
        group_mode=style_learning.LearningMode.OBSERVE,
        user_mode=style_learning.LearningMode.OBSERVE,
        feedback_mode=style_learning.FeedbackMode.OBSERVE,
        authorization_source=source,
        persona_configured=True,
        persona_size=style_learning.PersonaSizeBand.SHORT,
    )
    assert without_persona is not None and with_persona is not None
    assert without_persona.snapshot_id != with_persona.snapshot_id
    assert repo.restore_configuration(without_persona, authorization_source=source) is style_learning.AdminResult.SUCCESS


def test_reset_scopes_are_exact(tmp_path):
    repo = repository(tmp_path)
    prepare_group(repo)
    source = style_learning.AuthorizationSource.LOCAL
    assert repo.reset_admin_scope(style_learning.AdminTarget.GROUP_AUTOMATIC,
                                  authorization_source=source) is style_learning.AdminResult.SUCCESS
    assert repo.load_profile().observed_count == 0
    assert repo.feedback_diagnostics()["aggregate_count"] == 0


def test_audit_retention_is_bounded_and_contains_fixed_fields_only(tmp_path):
    repo = repository(tmp_path)
    source = style_learning.AuthorizationSource.LOCAL
    for index in range(300):
        mode = style_learning.LearningMode.INJECT if index % 2 else style_learning.LearningMode.OBSERVE
        assert repo.set_admin_mode(style_learning.AdminTarget.GROUP_MODE, mode,
                                   authorization_source=source) is style_learning.AdminResult.SUCCESS
    with sqlite3.connect(tmp_path / "group" / "style_profile.sqlite3") as connection:
        columns = tuple(row[1] for row in connection.execute("PRAGMA table_info(admin_audit)"))
        count = connection.execute("SELECT COUNT(*) FROM admin_audit").fetchone()[0]
    assert columns == (
        "sequence", "action", "target", "result", "authorization_source",
        "changed", "delta_count", "day_bucket",
    )
    assert count == 256


def test_user_admin_mutation_is_idempotent_in_audit_delta(tmp_path):
    repo = repository(tmp_path)
    source = style_learning.AuthorizationSource.LOCAL
    observation = style_learning.UserPreferenceObservation((("directness", "direct", True),))
    repo.observe_user(observation, speaker_key=key("c"), now=100)
    first = repo.mutate_user_preference(
        style_learning.AdminAction.REINFORCE_USER,
        key("c"),
        "directness",
        "direct",
        authorization_source=source,
        now=200,
    )
    second = repo.mutate_user_preference(
        style_learning.AdminAction.REINFORCE_USER,
        key("c"),
        "directness",
        "direct",
        authorization_source=source,
        now=200,
    )
    assert first is second is style_learning.AdminResult.SUCCESS
    events = repo.audit_events(limit=2)
    assert events[0].changed is False and events[0].delta_count == 0
    assert events[1].changed is True and events[1].delta_count == 1


def test_v4_rejects_same_columns_with_wrong_primary_key_and_unknown_trigger(tmp_path):
    repo = repository(tmp_path)
    prepare_group(repo)
    database = tmp_path / "group" / "style_profile.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.execute("ALTER TABLE admin_modes RENAME TO old_admin_modes")
        connection.execute("CREATE TABLE admin_modes(target TEXT, mode TEXT NOT NULL)")
        connection.execute("INSERT INTO admin_modes SELECT target, mode FROM old_admin_modes")
        connection.execute("DROP TABLE old_admin_modes")
    assert repo.load_profile().observed_count == 0

    other = repository(tmp_path / "other-root")
    prepare_group(other)
    other_database = tmp_path / "other-root" / "group" / "style_profile.sqlite3"
    with sqlite3.connect(other_database) as connection:
        connection.execute(
            "CREATE TRIGGER hostile_admin_trigger AFTER INSERT ON admin_audit BEGIN SELECT 1; END"
        )
    assert other.load_profile().observed_count == 0
