import json
from pathlib import Path

from qq_hermes_bridge.style_learning import (
    DEFAULT_STYLE_CARD,
    GroupStyleLearningService,
    LearningMode,
    StyleLearningPolicy,
)


FIXTURE = Path(__file__).parent / "fixtures" / "group_style_learning_replay.json"


def test_offline_replay_learned_card_improves_declared_fixture_fit(tmp_path):
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert payload["schema_version"] == 1
    policy = StyleLearningPolicy(
        min_samples=6,
        min_distinct_speakers=3,
        confidence_threshold=0.5,
        max_card_chars=220,
    )
    learned_hits = 0
    neutral_hits = 0
    total = 0
    for group_id, case in enumerate(payload["cases"], start=1):
        service = GroupStyleLearningService(
            tmp_path,
            policy=policy,
            default_mode=LearningMode.INJECT,
        )
        messages = case["messages"]
        for index, message in enumerate(messages):
            speaker = index % 3 + 1
            result = service.observe(
                group_id,
                speaker_key=f"{speaker:032x}",
                message=message,
                now=1000 + index,
            )
            assert result.status == "stored"
        card = service.style_card(group_id, now=1010)
        assert card.active is True
        for phrase in case["expected_phrases"]:
            total += 1
            learned_hits += int(phrase in card.text)
            neutral_hits += int(phrase in DEFAULT_STYLE_CARD)
        assert all(fragment not in card.text for fragment in case["forbidden_fragments"])
        assert "样本" not in card.text and "置信" not in card.text and "来源" not in card.text
    assert learned_hits == total
    assert learned_hits > neutral_hits
