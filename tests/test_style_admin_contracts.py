import copy
import pickle

import pytest

from qq_hermes_bridge.style_learning import admin_contracts as admin
from qq_hermes_bridge.style_learning.contracts import LearningMode
from qq_hermes_bridge.style_learning.feedback_contracts import FeedbackMode


def test_export_is_immutable_deterministic_and_content_safe():
    export = admin.NonContentExport(
        group_mode=LearningMode.INJECT,
        user_mode=LearningMode.OBSERVE,
        feedback_mode=FeedbackMode.APPLY,
        features=(admin.ExportFeature("message_length", "short", pinned=True),),
        users=(admin.ExportUserPreference("u1", "directness", "direct"),),
        persona_configured=True,
        persona_size=admin.PersonaSizeBand.SHORT,
        snapshot_id="a" * 32,
    )
    assert copy.copy(export) == export
    assert copy.deepcopy(export) == export
    assert pickle.loads(pickle.dumps(export)) == export
    assert export.to_public() == copy.deepcopy(export.to_public())
    assert export.digest() == copy.deepcopy(export).digest()
    rendered = repr(export)
    assert "short" not in rendered
    assert "direct" not in rendered


@pytest.mark.parametrize("payload", [
    {"name": "unknown", "value": "short"},
    {"name": "message_length", "value": "unknown"},
])
def test_feature_contract_rejects_hostile_values(payload):
    with pytest.raises(ValueError):
        admin.ExportFeature(**payload)


def test_export_rejects_duplicates_and_oversize():
    item = admin.ExportFeature("message_length", "short")
    with pytest.raises(ValueError):
        admin.NonContentExport(features=(item, item))
    with pytest.raises(TypeError):
        admin.NonContentExport(features=tuple(item for _ in range(admin.MAX_EXPORT_FEATURES + 1)))
    with pytest.raises(ValueError):
        admin.ExportUserPreference("u0", "directness", "direct")
    with pytest.raises(ValueError):
        admin.ExportUserPreference("u01", "directness", "direct")
    with pytest.raises(ValueError):
        admin.NonContentExport(snapshot_id="G" * 32)
    with pytest.raises(ValueError):
        admin.NonContentExport(version=True)


def test_preview_input_hides_text_and_rejects_conflicting_flags():
    preview = admin.SyntheticPreviewInput("这只是合成测试文本", quoted=True, user_identifier=123)
    assert "合成" not in repr(preview)
    assert "123" not in repr(preview)
    with pytest.raises(ValueError):
        admin.SyntheticPreviewInput("x", searched=True, uncertain=True)
    with pytest.raises(ValueError):
        admin.SyntheticPreviewInput("x" * (admin.MAX_SYNTHETIC_CHARS + 1))


def test_audit_and_preview_public_shapes_are_fixed():
    event = admin.AuditEvent(
        1,
        admin.AdminAction.PIN,
        admin.AdminTarget.GROUP_FEATURE,
        admin.AdminResult.SUCCESS,
        admin.AuthorizationSource.LOCAL,
        changed=True,
        delta_count=1,
    )
    assert set(event.to_public()) == {
        "sequence", "action", "target", "result", "authorization_source",
        "changed", "delta_count", "day_bucket",
    }
    result = admin.SyntheticPreviewResult(
        reply_brief=(("mode", "answer"),),
        selected_categories=("message_length",),
    )
    public = result.to_public()
    assert public["content_hidden"] is True
    assert public["side_effect_free"] is True
    assert "prompt" not in public and "reply" not in public
    with pytest.raises(ValueError):
        admin.SyntheticPreviewResult(reply_brief=(("mode", "private content"),))
    with pytest.raises(ValueError):
        admin.SyntheticPreviewResult(
            reply_brief=(("mode", "answer"),),
            group_style=(("message_length", "private"),),
        )


def test_band_helpers_are_bounded():
    assert admin.confidence_band(float("nan")) is admin.ConfidenceBand.LOW
    assert admin.confidence_band(.9) is admin.ConfidenceBand.HIGH
    assert admin.freshness_band(-1) is admin.FreshnessBand.UNKNOWN
    assert admin.persona_size_band(2000) is admin.PersonaSizeBand.LONG
