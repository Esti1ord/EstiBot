import sqlite3
import time

import pytest

from qq_hermes_bridge import session_rhythm, style_learning, style_preview


def service(tmp_path, mode=style_learning.LearningMode.INJECT):
    return style_learning.GroupStyleLearningService(
        tmp_path,
        policy=style_learning.StyleLearningPolicy(min_samples=2, min_distinct_speakers=2, confidence_threshold=.2),
        default_mode=mode,
        default_user_mode=style_learning.LearningMode.DISABLED,
    )


@pytest.mark.parametrize("text,expected", [
    ("这个接口怎么修？", "answer"),
    ("笑死，这也行", "banter"),
    ("今天真的累死了", "comfort"),
    ("我不同意这个说法", "disagree"),
])
def test_preview_reuses_reply_brief_and_hides_topic(tmp_path, text, expected):
    result = style_preview.preview_style(
        1,
        style_learning.SyntheticPreviewInput(text),
        style_service=service(tmp_path),
    )
    public = result.to_public()
    assert public["reply_brief"]["mode"] == expected
    assert "topic" not in public["reply_brief"]
    assert text not in str(public)
    assert public["side_effect_free"] is True


def test_preview_is_deterministic_and_does_not_write_learning_feedback_or_session(tmp_path):
    learning = service(tmp_path)
    observation = style_learning.FeatureObservation((("message_length", "short"),))
    learning.observe_observation(1, speaker_key="a" * 32, observation=observation, now=100)
    learning.observe_observation(1, speaker_key="b" * 32, observation=observation, now=200)
    database = tmp_path / "1" / "style_profile.sqlite3"
    with sqlite3.connect(database) as connection:
        before = {
            table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ("aggregate_signals", "signal_speakers", "feedback_events", "feedback_aggregates", "admin_audit")
        }
    state = session_rhythm.SessionRhythmState()
    request = style_learning.SyntheticPreviewInput("这个怎么处理？", searched=True)
    first = style_preview.preview_style(1, request, style_service=learning, session_state=state)
    second = style_preview.preview_style(1, request, style_service=learning, session_state=state)
    assert first == second
    assert state == session_rhythm.SessionRhythmState()
    with sqlite3.connect(database) as connection:
        after = {
            table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in before
        }
    assert after == before


def test_preview_cold_start_creates_no_storage_or_service_cache(tmp_path):
    learning = service(tmp_path)
    before_repositories = dict(learning._repositories)
    before_modes = set(learning._admin_modes_loaded)
    result = style_preview.preview_style(
        1,
        style_learning.SyntheticPreviewInput("这个合成问题怎么处理？"),
        style_service=learning,
    )
    assert result.reply_brief
    assert not tmp_path.exists() or not tuple(tmp_path.rglob("*"))
    assert learning._repositories == before_repositories
    assert learning._admin_modes_loaded == before_modes


def test_preview_existing_profile_does_not_change_database_files_or_cache(tmp_path):
    learning = service(tmp_path)
    observation = style_learning.FeatureObservation((("message_length", "short"),))
    current = time.time()
    learning.observe_observation(1, speaker_key="a" * 32, observation=observation, now=current - 1)
    learning.observe_observation(1, speaker_key="b" * 32, observation=observation, now=current)
    cached_card = learning.style_card(1, now=current)
    group_dir = tmp_path / "1"
    before = {path.name: path.read_bytes() for path in group_dir.iterdir() if path.is_file()}
    before_repositories = dict(learning._repositories)
    before_modes = set(learning._admin_modes_loaded)
    result = style_preview.preview_style(
        1,
        style_learning.SyntheticPreviewInput("继续说说", reply_to_bot=True),
        style_service=learning,
        group_style_card=cached_card,
    )
    after = {path.name: path.read_bytes() for path in group_dir.iterdir() if path.is_file()}
    assert result.group_style == (("message_length", "short"),)
    assert after == before
    assert learning._repositories == before_repositories
    assert learning._admin_modes_loaded == before_modes


@pytest.mark.parametrize("compiler", ["social_v2", "envelope", "legacy"])
def test_preview_covers_exact_compiler_rollbacks(tmp_path, compiler):
    result = style_preview.preview_style(
        1,
        style_learning.SyntheticPreviewInput("继续说说", reply_to_bot=True),
        style_service=service(tmp_path, style_learning.LearningMode.DISABLED),
        compiler=compiler,
    )
    assert result.compiler == compiler
    assert result.group_style == ()


def test_legacy_preview_ignores_active_new_style_layers(tmp_path):
    learning = service(tmp_path)
    active_group = style_learning.StyleCard(
        "safe active group style",
        active=True,
        qualified_signal_count=1,
        applied_features=(("message_length", "short"),),
    )
    result = style_preview.preview_style(
        1,
        style_learning.SyntheticPreviewInput("继续说说", reply_to_bot=True),
        style_service=learning,
        compiler="legacy",
        group_style_card=active_group,
    )
    assert result.group_style == ()
    assert result.user_style == ()
    assert result.selected_categories == ()
    assert result.precedence_applied is False


def test_proactive_preview_silence_and_uncertain_are_pre_model(tmp_path):
    learning = service(tmp_path)
    no_window = style_preview.preview_style(
        1,
        style_learning.SyntheticPreviewInput("随便聊聊", proactive=True, insertion_point=False),
        style_service=learning,
    )
    uncertain = style_preview.preview_style(
        1,
        style_learning.SyntheticPreviewInput("今天结果呢", proactive=True, uncertain=True),
        style_service=learning,
    )
    assert no_window.silent is True
    assert uncertain.silent is True
