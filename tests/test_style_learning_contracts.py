import copy
import pickle
from pathlib import Path

import pytest

from qq_hermes_bridge.style_learning import (
    DEFAULT_STYLE_CARD,
    FeatureObservation,
    LearningMode,
    StyleCard,
    StyleLearningPolicy,
    TokenControl,
)


def test_modes_default_to_observe_and_policy_is_bounded():
    assert LearningMode.normalize(None) is LearningMode.OBSERVE
    assert LearningMode.normalize("inject") is LearningMode.INJECT
    assert LearningMode.normalize("unexpected") is LearningMode.OBSERVE
    policy = StyleLearningPolicy(
        min_samples=-5,
        min_distinct_speakers=99_999,
        confidence_threshold=float("nan"),
        half_life_days=float("inf"),
        max_input_chars=99_999,
    )
    assert policy.min_samples == 2
    assert policy.min_distinct_speakers == 100
    assert policy.confidence_threshold == 0.58
    assert policy.half_life_days == 45.0
    assert policy.max_input_chars == 2000


def test_content_bearing_contracts_have_safe_repr_and_round_trip():
    observation = FeatureObservation(
        features=(("message_length", "short"),),
        address_tokens=("兄弟们",),
        discourse_tokens=("笑死",),
    )
    card = StyleCard("TOP_SECRET_STYLE", active=True, qualified_signal_count=3)
    control = TokenControl("discourse", "笑死")
    for value in (observation, card, control):
        assert "TOP_SECRET" not in repr(value)
        assert "笑死" not in repr(value)
        assert copy.copy(value) == value
        assert copy.deepcopy(value) == value
        assert pickle.loads(pickle.dumps(value)) == value
    assert DEFAULT_STYLE_CARD in StyleCard().text


def test_contracts_reject_hostile_or_untyped_containers_without_coercion():
    class Hostile:
        def __str__(self):
            raise AssertionError("must not stringify")

        def __iter__(self):
            raise AssertionError("must not iterate")

    with pytest.raises(TypeError):
        FeatureObservation(features=Hostile())
    with pytest.raises(ValueError):
        TokenControl("discourse", "x" * 20)
    with pytest.raises(ValueError):
        TokenControl("discourse", "未经批准")
    with pytest.raises((TypeError, ValueError)):
        FeatureObservation(features=(("message_length", "RAW_PRIVATE_TEXT"),))
    with pytest.raises((TypeError, ValueError)):
        FeatureObservation(features=(("message_length", "short"),) * 100)
    with pytest.raises(ValueError):
        StyleCard("")


def test_style_learning_package_has_no_runtime_transport_or_hermes_imports():
    root = Path(__file__).resolve().parents[1] / "qq_hermes_bridge" / "style_learning"
    source = "\n".join(path.read_text(encoding="utf-8") for path in sorted(root.glob("*.py")))
    forbidden = (
        "qq_hermes_bridge.runtime",
        "from qq_hermes_bridge import runtime",
        "httpx",
        "fastapi",
        "onebot",
        "model_client",
        "search_runtime",
        "hermes",
        "subprocess",
    )
    lowered = source.lower()
    assert all(token not in lowered for token in forbidden)
