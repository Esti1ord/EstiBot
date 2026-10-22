import pytest
from qq_hermes_bridge.vision import clip_result


@pytest.mark.parametrize('budget', [1, 2, 8, 20])
def test_ellipsis_counts_inside_result_budget(budget):
    value = clip_result('中文 result ' * 10, budget)
    assert len(value) <= budget and value.endswith('…')


def test_zero_still_means_unbounded_and_short_text_unchanged():
    assert clip_result(' text ', 0) == 'text'
    assert clip_result(' text ', 4) == 'text'
