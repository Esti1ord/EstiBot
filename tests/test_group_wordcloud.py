"""Invented-only local word clouds: no provider calls or QQ traffic."""
import asyncio
from datetime import datetime
import io

from PIL import Image
import pytest

from qq_hermes_bridge import fun_commands, group_wordcloud
from test_fun_commands import owner, add, NOW
from test_action_tools import executor


def snapshot(tool, **kwargs):
    start, end, label = group_wordcloud.period_bounds('today', NOW)
    return {**tool.wordcloud_snapshot(start, end, **kwargs), 'label': label}


@pytest.mark.parametrize('period,start,end', [
    ('today', '2026-10-14T00:00:00+08:00', NOW),
    ('yesterday', '2026-10-13T00:00:00+08:00', NOW-43200),
    ('last_7_days', '2026-10-08T00:00:00+08:00', NOW),
])
def test_beijing_calendar_periods(period, start, end):
    since, until, label = group_wordcloud.period_bounds(period, NOW)
    assert since == datetime.fromisoformat(start).timestamp()
    assert until == end and label.startswith(start[:10])


def test_complete_corpus_raw_counts_and_real_png(tmp_path):
    archive, tool, _ = owner(tmp_path)
    for mid in range(1, 171):
        add(archive, '苹果 香蕉 苹果', mid=mid)
    # Beyond the daily report's 300-character sample length.
    add(archive, '西瓜 ' * 120 + '菠萝', mid=171)
    data = snapshot(tool)
    counts = group_wordcloud.frequencies(data['texts'])
    assert counts == {'苹果': 340, '香蕉': 170, '西瓜': 120, '菠萝': 1}
    assert data['count'] == 171 and data['members'] == 1 and not data['partial']
    png = group_wordcloud.render(data)
    image = Image.open(io.BytesIO(png))
    assert image.format == 'PNG' and image.size == (904, 510)
    assert image.getbbox()


def test_same_group_own_text_only_and_source_lifetime(tmp_path):
    archive, tool, guards = owner(tmp_path)
    add(archive, '苹果', mid=1)
    add(archive, '香蕉', mid=2, user=33)
    add(archive, '过期', mid=3, when=NOW-86400)
    add(archive, '其他群', mid=4, group=102)
    add(archive, '/stat', mid=5)
    add(archive, '撤回', mid=6)
    archive.revoke_shared(101, '6')
    add(archive, '删除', mid=7)
    tool.excluded = lambda: frozenset({tool.keyer(101, 'turn', '7')})
    add(archive, '请求本身', mid=8)
    add(archive, mid=9, segments=[{'type': 'forward', 'data': {'id': 'invented'}}])
    add(archive, mid=10, segments=[{'type': 'reply', 'data': {'id': '1'}},
        {'type': 'at', 'data': {'qq': '33'}}, {'type': 'image', 'data': {'file': 'test.png'}},
        {'type': 'text', 'data': {'text': '西瓜 https://example.test/private 1234'}}])
    assert archive.archive_outbound(101, 999, '机器人说话', {'message_id': 11}) == 'stored'
    data = snapshot(tool, blocked={33}, request_id='8')
    assert data['count'] == 2 and data['members'] == 1
    assert group_wordcloud.frequencies(data['texts']) == {'苹果': 1, '西瓜': 1}
    assert all(g() for g in guards)
    for path in (tmp_path/'archive').rglob('*.jsonl'):
        path.unlink()
    assert not all(g() for g in guards)
    assert snapshot(tool)['count'] == 0


def test_literal_brackets_are_words_not_transport_markers(tmp_path):
    archive, tool, _ = owner(tmp_path)
    add(archive, '[图片] https://example.test/hidden 的 是 12345')
    assert group_wordcloud.frequencies(snapshot(tool)['texts']) == {'图片': 1}
    assert group_wordcloud.render({'texts': ['的 是 12345']}) is None


def test_tool_admission_defaults_dedupe_and_no_command_alias(monkeypatch):
    b, event, _, _, _, execute = executor(monkeypatch)
    monkeypatch.setattr(b, 'WORDCLOUD_ENABLED', True)
    jobs = []
    class Jobs:
        def submit(self, received, kind, content, *args):
            jobs.append((received, kind, content))
            return 'accepted'
    monkeypatch.setattr(b, 'FUN_JOBS', Jobs())
    async def run():
        assert (await execute('wordcloud'))['status'] == 'accepted'
        assert (await execute('wordcloud'))['status'] == 'accepted'
        assert (await execute('wordcloud', period='forever'))['status'] == 'invalid_arguments'
        assert (await execute('wordcloud', group_id=102))['status'] == 'invalid_arguments'
        monkeypatch.setattr(b, 'WORDCLOUD_ENABLED', False)
        assert (await execute('wordcloud', period='yesterday'))['status'] == 'unavailable'
    asyncio.run(run())
    assert len(jobs) == 1 and jobs[0][1:] == ('wordcloud', 'today')
    assert jobs[0][0]['message'] == event['message']
    assert fun_commands.parse_text('/wordcloud') is None
    assert fun_commands.parse_text('/词云') is None


@pytest.mark.parametrize('change', [None, 'recall', 'block', 'disable'])
def test_background_ack_image_and_source_guard(monkeypatch, change):
    from test_fun_runtime import setup_runtime
    from qq_hermes_bridge import group_moderation
    b, event = setup_runtime(monkeypatch, '看看今天的词云')
    monkeypatch.setattr(b, 'WORDCLOUD_ENABLED', True)
    monkeypatch.setattr(b, 'GROUP_MODERATION', group_moderation.Store(None))
    monkeypatch.setattr(b, 'prepare_wordcloud', lambda *args: {'texts': ['苹果'], 'label': '2026-10-14', 'count': 1, 'members': 1})
    def forbidden(*args, **kwargs):
        pytest.fail('word clouds must not use remote models or drawing quotas')
    monkeypatch.setattr(b, 'run_text_http_result', forbidden)
    monkeypatch.setattr(b, 'prepare_draw_prompt', forbidden)
    monkeypatch.setattr(b.DRAW_QUOTA, 'reserve', forbidden)
    def render(data):
        if change == 'recall':
            b._reply_trace_epochs[event['group_id']] = 999
        elif change == 'block':
            b.GROUP_MODERATION.groups[event['group_id']] = {22}
        elif change == 'disable':
            b.WORDCLOUD_ENABLED = False
        return b'local-png'
    monkeypatch.setattr(group_wordcloud, 'render', render)
    sent = []
    async def send(group, message, *, before_send, **kwargs):
        assert group == event['group_id']
        if before_send():
            return {}, True
        sent.append(message)
        return {'status': 'ok', 'data': {'message_id': 123}}, False
    monkeypatch.setattr(b, 'send_group_msg_rate_limited', send)
    async def run():
        epoch = b._reply_trace_epochs.get(event['group_id'], 0)
        assert b.FUN_JOBS.submit(event, 'wordcloud', 'today', epoch, b.process_fun_request, b.fun_failed) == 'accepted'
        await asyncio.gather(*(task for _, task in b.FUN_JOBS.active.values()))
        await b.FUN_JOBS.close()
    asyncio.run(run())
    assert len(sent) == (2 if change is None else 1)
    if change is None:
        assert any(segment['type'] == 'image' for segment in sent[-1])
        assert [segment['data']['text'] for segment in sent[-1] if segment['type'] == 'text'] == ['2026-10-14']


def test_runtime_reads_actual_local_snapshot(monkeypatch, tmp_path):
    from test_history_query import setup
    from test_fun_runtime import setup_runtime
    b, event = setup_runtime(monkeypatch)
    group = event['group_id']
    archive, keyer, _ = setup(tmp_path, group)
    add(archive, '苹果 苹果 香蕉', group=group, mid=1)
    add(archive, '屏蔽内容', group=group, mid=2, user=33)
    monkeypatch.setattr(b, 'CHAT_ARCHIVE_CONFIG', archive.config)
    monkeypatch.setattr(b, 'CHAT_ARCHIVE_SERVICE', archive)
    monkeypatch.setattr(b, 'memory_opaque_key', keyer)
    job = fun_commands.Job(event, 'wordcloud', 'today', 0)
    data = b.prepare_wordcloud(job, NOW, frozenset({33}))
    assert group_wordcloud.frequencies(data['texts']) == {'苹果': 2, '香蕉': 1}
    assert data['count'] == 1 and data['cutoff'] == '2026-10-14 12:00'
    assert job.sources_available()


def test_width_normalization_and_english_frequency():
    assert group_wordcloud.frequencies(['Ｐｙｔｈｏｎ Python ＧＰＴ６ gpt6 哈哈哈']) == {
        'python': 2, 'gpt6': 2, '哈哈哈': 1}


def test_expression_metadata_is_not_user_vocabulary(tmp_path):
    archive, tool, _ = owner(tmp_path)
    add(archive, mid=1, segments=[
        {'type': 'face', 'data': {'id': '14'}},
        {'type': 'mface', 'data': {'summary': '开心'}},
        {'type': 'file', 'data': {'name': '假文件.txt'}},
        {'type': 'dice', 'data': {'result': 3}},
        {'type': 'text', 'data': {'text': '苹果'}}])
    assert group_wordcloud.frequencies(snapshot(tool)['texts']) == {'苹果': 1}
