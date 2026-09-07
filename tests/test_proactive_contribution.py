"""Bounded whole-output contribution cases; no model or runtime imports."""
import pytest

from qq_hermes_bridge import model_output


@pytest.mark.parametrize("text", ["确实。", "  有道理！", "建议大家理性讨论", "这下懂了"])
def test_empty_unsolicited_contribution_is_suppressed_but_requested_ack_is_not(text):
    assert model_output.proactive_output_has_no_contribution(text)
    assert not model_output.proactive_output_has_no_contribution(text, response_requested=True)


@pytest.mark.parametrize("text", ["确实，不过第三项预算没算。", "抱抱", "我在", "不客气", "先离开有烟的房间", "" , "有道理" * 30])
def test_actual_content_support_and_oversized_input_are_not_guessed_away(text):
    assert not model_output.proactive_output_has_no_contribution(text)


def test_no_coercion_of_hostile_or_truthy_inputs():
    assert not model_output.proactive_output_has_no_contribution(object())
    assert not model_output.proactive_output_has_no_contribution("确实", response_requested="false")
