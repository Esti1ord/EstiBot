import io

from PIL import Image
import pytest

from qq_hermes_bridge import daily_report


@pytest.mark.parametrize('persona,identity', [
    ('', ('Esti', 'ESTI', 'Esti 的群聊小记')),
    ('洛琪希', ('洛琪希', 'ROXY', '洛琪希的课后小记')),
    ('rOxY', ('洛琪希', 'ROXY', '洛琪希的课后小记')),
])
def test_report_identity_and_render(persona, identity, monkeypatch):
    snapshot = dict(count=3, members=2, samples=[], day='2026-11-15', peak='12:00', cutoff='15:00', partial=False)
    kwargs = {'persona': persona} if persona else {}
    assert daily_report.role_identity(**kwargs) == identity
    prompt = daily_report.prompt(snapshot, **kwargs)
    fallback = daily_report.normalize('', snapshot, **kwargs)
    assert fallback['fallback']
    if persona:
        assert prompt.startswith('你是洛琪希')
        assert fallback['comment'] == '这次趣事整理暂未完成，先把本群已保存的聊天统计交给大家。'
    else:
        assert 'Esti' in prompt
        assert all(name not in prompt + str(fallback) for name in ('洛琪希', 'ROXY'))
        assert fallback['comment'] == '今日共记录 3 条本群消息，先奉上统计版小报。'

    drawn = []
    original = daily_report.ImageDraw.ImageDraw.text
    def record(draw, position, text, *args, **options):
        drawn.append(text)
        return original(draw, position, text, *args, **options)
    monkeypatch.setattr(daily_report.ImageDraw.ImageDraw, 'text', record)
    image = daily_report.render(snapshot, dict(fallback, fallback=False), **kwargs)
    with Image.open(io.BytesIO(image)) as output:
        assert output.format == 'PNG'
        output.verify()
    assert f'{identity[1]} / 群聊趣事日报' in drawn
    assert identity[2] in drawn
    assert any(line.endswith(' · ' + identity[0]) for line in drawn)


def test_custom_persona_prompt_is_bounded():
    prompt = daily_report.prompt({'samples': []}, persona='  ' + '甲' * 801)
    assert '本群当前机器人人设' in prompt
    assert '甲' * 800 in prompt and '甲' * 801 not in prompt
