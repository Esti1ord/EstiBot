"""Budget closure retains evidence and produces an answer instead of tool loops."""
import asyncio
import json

import pytest

from qq_hermes_bridge import answer_agent, model_client, native_chat, reply_actions
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_reply_actions import targets


def run(replies, observations, *, selected=None, **kwargs):
    seen, executed = [], []
    responses = iter(replies)
    values = iter(observations)
    async def complete(session, schemas, allow, *args):
        seen.append((json.loads(json.dumps(session)), schemas, allow))
        return next(responses)
    async def execute(name, args, timeout):
        executed.append((name, args))
        return next(values)
    result = asyncio.run(answer_agent.run([{"role": "user", "content": "谁是这个群友？"}],
        tools=answer_agent.TOOLS, complete=complete, execute=execute,
        accept=bool, repair=lambda _: "repair", targets=selected, **kwargs))
    return result, seen, executed


def test_context_exhaustion_preserves_closure_and_earlier_evidence():
    result, seen, executed = run([
        turn(calls=[("search_history", {"query": "alias"}),
                    ("query_history", {"mode": "read", "message": "h1"}),
                    ("search_history", {"query": "extra"})]),
        turn(calls=[("query_history", {"mode": "read", "message": "h2"})]),
        turn("能确认的是已有那条记录；具体身份还不能确定。"),
    ], ["EARLIER_EVIDENCE", "detail " * 1500],
       # Leave room for today's protocol/catalog and the first source; the
       # 10,500-char second source must still overflow this synthetic budget.
       selected=targets(make_at_event()), context_budget=9000)
    assert result.text and not result.reason and result.rounds == 3
    assert len(executed) == 2  # The rest of the batch is already out of input space.
    final, schemas, allow = seen[-1]
    assert allow is False and [s['function']['name'] for s in schemas] == ['choose_delivery']
    assert any(m.get('content') == 'EARLIER_EVIDENCE' for m in final)
    assert any('本轮资料读取已经结束' in m.get('content', '') for m in final)
    stopped = [m['content'] for m in final if m['role'] == 'tool' and '工具预算已用完' in m['content']]
    assert len(stopped) == 2 and all('根据已取得资料回答' in s for s in stopped)
    assert not any('预算内可细化查询' in m.get('content', '') for m in final)
    assert result.delivery.action == 'speak'


def test_unavailable_retrieval_on_final_round_gets_one_bounded_body_wrapup():
    result, seen, executed = run([
        turn(calls=[('search_history', {'query': 'alias'})]),
        turn(calls=[('query_history', {'mode': 'read', 'message': 'h1'})]),
        turn('从刚才记录看，只能确定这是个称呼。'),
    ], ['EARLIER_EVIDENCE'], selected=targets(make_at_event()), max_rounds=2)
    assert result.text and result.rounds == 3 and len(executed) == 1
    assert seen[-1][2] is False
    assert any(m.get('content') == 'EARLIER_EVIDENCE' for m in seen[-1][0])


def test_budget_closure_preserves_discretionary_silence():
    result, seen, executed = run([
        turn(calls=[('search_history', {'query': 'alias'})]),
        turn(calls=[('skip_reply', {})]),
    ], ['evidence'], selected=targets(), max_rounds=2)
    assert result.delivery == reply_actions.Delivery('silence') and not result.text
    assert seen[-1][2] is True and len(executed) == 1


def test_persistent_stale_calls_do_not_extend_the_shared_round_bound():
    result, seen, executed = run([
        turn(calls=[('search_history', {'query': 'alias'})]),
        turn(calls=[('query_history', {'mode': 'read', 'message': 'h1'})]),
        turn(calls=[('query_history', {'mode': 'read', 'message': 'h1'})]),
    ], ['evidence'], selected=targets(make_at_event()), max_rounds=2)
    assert not result.text and result.reason == 'round_budget'
    assert len(seen) == 3 and len(executed) == 1


@pytest.mark.parametrize('selected', [None, targets(make_at_event())])
def test_ordinary_final_round_asks_to_answer_before_the_call(selected):
    result, seen, _ = run([
        turn(calls=[('search_history', {'query': 'alias'})]), turn('直接答案。'),
    ], ['evidence'], selected=selected, max_rounds=2)
    assert result.text == '直接答案。' and result.rounds == 2
    assert '本轮资料读取已经结束' in seen[-1][0][-1]['content']


def test_native_budget_closure_disables_tools_in_actual_request(monkeypatch):
    import httpx
    monkeypatch.setenv('BUDGET_TEST_KEY', 'invented')
    payloads = []
    def handler(req):
        payloads.append(json.loads(req.content))
        response = (turn(calls=[('search_history', {'query': 'alias'})])
                    if len(payloads) == 1 else turn('只能确认已有那条记录。'))
        return httpx.Response(200, json={'choices': [{'message': response.message}]})
    async def complete(session, schemas, allow, *args):
        return await native_chat.complete(session, schemas, allow_tools=allow,
            config=model_client.OpenAICompatibleTextConfig(
                'https://api.deepseek.com/v1', 'deepseek-flash', 'BUDGET_TEST_KEY', 2, 0, 8192, 'low'),
            transport=httpx.MockTransport(handler))
    async def execute(*args):
        return 'detail ' * 1500
    result = asyncio.run(answer_agent.run([{'role': 'user', 'content': '谁是这个群友？'}],
        tools=answer_agent.TOOLS, complete=complete, execute=execute,
        accept=bool, repair=lambda _: 'repair', targets=targets(make_at_event()), context_budget=6000))
    assert result.text and result.rounds == 2
    assert [p['tool_choice'] for p in payloads] == ['auto', 'none']
    assert payloads[-1]['thinking'] == {'type': 'enabled'}
