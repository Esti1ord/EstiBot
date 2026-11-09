"""Invented-only report coverage; no real model, QQ sends or downloads."""
import asyncio
from datetime import date, datetime
import io
import json

from PIL import Image
import pytest

from qq_hermes_bridge import daily_report, fun_commands, history_query, source_lifetime
from test_history_query import setup, add, NOW


@pytest.mark.parametrize('text,expected', [('/日报', ('daily', '')), (' /DAILY 昨天 ', ('daily', '昨天')),
    ('/表情 上下 好 | 坏', None), ('/meme 摸摸', None),
    ('他说/日报', None), ('/日报foo', None), ('/dailyish', None)])
def test_command_boundaries(text, expected):
    assert fun_commands.parse_text(text) == expected


def test_outer_segments_only_and_operand_mentions():
    assert fun_commands.parse_event({'message': [
        {'type': 'reply', 'data': {'id': 1, 'text': '/日报'}},
        {'type': 'at', 'data': {'qq': '222'}},
        {'type': 'text', 'data': {'text': '/日报 昨天'}},
        {'type': 'image', 'data': {'url': 'https://example.test/a.png'}},
    ]}) == ('daily', '昨天')
    assert fun_commands.parse_event({'message': [{'type': 'forward', 'data': {'content': '/日报'}}]}) is None
    assert fun_commands.parse_event({'message': [{'type': 'reply', 'data': {'text': '/日报'}}]}) is None


def owner(tmp_path, group=101):
    archive, service, repo, _ = setup(tmp_path, group)
    guards = []
    tool = history_query.HistoryTools(archive, group, keyer=service.opaque_key,
        excluded=repo.history_excluded_turn_keys, bot_id='999',
        source_observer=lambda path: guards.append(source_lifetime.file_watch(path)))
    return archive, tool, guards


def snapshot(tool):
    return tool.daily_snapshot(date(2026, 10, 14), cutoff=NOW)


def test_report_date_group_bot_command_and_forward_boundaries(tmp_path):
    archive, tool, guards = owner(tmp_path)
    add(archive, '第一次烤面包变成了煤球', mid=1)
    add(archive, '昨天的消息', mid=2, when=NOW-86400)
    add(archive, '/日报', mid=3)
    add(archive, '别的群', mid=4, group=102)
    add(archive, '未来的消息', mid=5, when=NOW+60)
    result = snapshot(tool)
    assert result['count'] == 1 and result['members'] == 1
    assert result['samples'][0]['text'] == '第一次烤面包变成了煤球'
    assert all(g() for g in guards)
    tool.excluded = lambda: frozenset({tool.keyer(101, 'turn', '1')})
    assert snapshot(tool)['count'] == 0
    tool.excluded = lambda: frozenset()
    assert archive.revoke_shared(101, '1') == 'stored'
    assert snapshot(tool)['count'] == 0


def test_report_sources_removed_after_read(tmp_path):
    archive, tool, guards = owner(tmp_path)
    add(archive, '独有消息')
    assert snapshot(tool)['count'] == 1
    for path in (tmp_path/'archive').rglob('*.jsonl'):
        path.unlink()
    assert not all(g() for g in guards)
    assert snapshot(tool)['count'] == 0


def test_sampling_keeps_both_ends_and_actual_counts(tmp_path):
    archive, tool, _ = owner(tmp_path)
    for i in range(170):
        add(archive, f'第{i}条聊天', mid=i+1, when=NOW-1000+i, user=22+i%3)
    result = snapshot(tool)
    assert result['count'] == 170 and result['members'] == 3 and len(result['samples']) == 160
    assert result['samples'][0]['text'] == '第0条聊天'
    assert result['samples'][-1]['text'] == '第169条聊天'


def test_report_never_accepts_invented_quote_author_or_missing_sources(tmp_path):
    archive, tool, _ = owner(tmp_path)
    add(archive, '第一次烤面包变成了煤球', name='小甲')
    data = snapshot(tool)
    raw = {'title': '今天真热闹', 'topics': [
        {'title': '烤面包', 'body': '大家聊了烤面包。', 'sources': ['m1']},
        {'title': '虚构', 'body': '没人说的事', 'sources': ['m999']}],
        'quotes': [{'source': 'm1', 'quote': '烤面包变成了煤球', 'author': '伪造姓名'},
                   {'source': 'm1', 'quote': '我获得了世界冠军'}], 'comment': '下次记得看一眼烤箱。'}
    report = daily_report.normalize(json.dumps(raw, ensure_ascii=False), data)
    assert len(report['topics']) == 1 and len(report['quotes']) == 1
    assert report['quotes'][0]['author'] == '小甲'
    assert not report['fallback']
    assert daily_report.normalize('{broken', data)['fallback']
    assert daily_report.normalize('{"topics":null}', data)['fallback']
    image = daily_report.render(data, report)
    with Image.open(io.BytesIO(image)) as result:
        assert result.width == 960 and result.height > 600


def test_dates_validation():
    now = datetime.fromisoformat('2026-11-09T02:00:00+08:00')
    assert daily_report.report_day('昨天', now) == date(2026, 11, 8)
    with pytest.raises(fun_commands.InputError):
        daily_report.report_day('2026-11-10', now)


def test_jobs_no_queue_dedup_recall_and_shutdown():
    async def run():
        jobs = fun_commands.Jobs()
        gate = asyncio.Event()
        calls = []
        async def process(job):
            calls.append(job.kind)
            await gate.wait()
        async def failed(*args):
            pytest.fail('unexpected error')
        event = {'group_id': 1, 'message_id': 1}
        assert jobs.submit(event, 'daily', '', 0, process, failed) == 'accepted'
        assert jobs.submit(event, 'daily', '', 0, process, failed) == 'duplicate'
        assert jobs.submit({**event, 'message_id': 2}, 'daily', '', 0, process, failed) == 'busy'
        assert jobs.submit({**event, 'message_id': 3}, 'meme', '', 0, process, failed) == 'unavailable'
        assert jobs.submit({**event, 'group_id': 2, 'message_id': 4}, 'daily', '', 0, process, failed) == 'accepted'
        await asyncio.sleep(0)
        assert calls == ['daily', 'daily']
        jobs.invalidate(1)
        await jobs.close()
        assert not jobs.active
    asyncio.run(run())
