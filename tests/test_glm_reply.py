"""Exercise the same GLM entry point and host tool loop used by the release candidate."""
import asyncio
import json
import time

from qq_hermes_bridge import answer_budget, glm_chat_eval as chat, glm_group_reply as glm_reply, logic_eval, native_chat


def config():
    return chat.model_client.OpenAICompatibleTextConfig(
        base_url="unused", model=glm_reply.MODEL, api_key_env="unused", timeout=55, max_output_tokens=1024
    )


def test_required_reply_reaches_decision_and_public_text():
    case = logic_eval.dataset("dev")[0]
    prepared = logic_eval.prepare(case, "deployed_glm")
    calls = []

    async def complete(messages, schemas, **kwargs):
        calls.append(messages)
        body = {"result": "待核对"} if len(calls) == 1 else ({"options":["手柄"]} if len(calls) == 2 else {"answer":"手柄"})
        return native_chat.Turn(True, message={"role": "assistant", "content": json.dumps(body)}, output_tokens=12)

    row, _ = asyncio.run(chat.evaluate(case.case, prepared, config(), complete=complete,
        runtime_glm=True, sandbox_factory=lambda c, p: logic_eval.FixtureTools(case, p)))
    assert row["messages"][0]["text"] == "手柄"
    assert row["ledger"]["model_attempts"] == 3
    assert row["ledger"]["reserved_tokens"] == 0
    assert row["ledger"]["output_tokens"] == 36
    assert json.loads(calls[0][1]["content"])["当前"]["必须回应"]


def test_withdrawn_sources_are_not_sent():
    ledger = answer_budget.Budget(time.monotonic()+2)

    async def forbidden(*args, **kwargs):
        raise AssertionError("withdrawn material reached provider")

    turn = asyncio.run(glm_reply.complete([], [], view=glm_reply.View({}, {}, {}, ""),
        config=config(), allow_tools=True, ledger=ledger, available=lambda: False, provider=forbidden))
    assert turn.reason == "controller_source_changed"
    assert ledger.attempts == 0


def test_no_projection_for_other_models_or_omitted_current_message():
    case = logic_eval.dataset("dev")[0]
    p = logic_eval.prepare(case, "deployed_glm")
    system = p.messages[0]["content"]
    assert glm_reply.snapshot(p.messages, "other-model", system, p.controller) is None
    assert glm_reply.snapshot(p.messages[:1], glm_reply.MODEL, system, p.controller) is None


def test_timeout_charges_the_estimate_and_allows_one_real_retry():
    calls = []
    ledger = answer_budget.Budget(time.monotonic()+55)
    async def provider(messages, schemas, **kwargs):
        calls.append(kwargs['config'].max_output_tokens)
        if len(calls) == 1:
            return native_chat.Turn(False, reason='timeout')
        return native_chat.Turn(True, message={'role':'assistant','content':'{"tool":"skip_reply","args":{}}'}, output_tokens=30)

    from dataclasses import replace
    view = glm_reply.View({'实际提及':[]}, {}, {'机器人账号':None}, '')
    schema = {'type':'function','function':{'name':'skip_reply','description':'保持沉默',
              'parameters':{'type':'object','properties':{}}}}
    turn = asyncio.run(glm_reply.complete([], [schema], view=view, config=replace(config(),max_output_tokens=8192),
        allow_tools=True, ledger=ledger, provider=provider))
    assert turn.ok and turn.message['tool_calls'][0]['function']['name'] == 'skip_reply'
    assert calls == [3072,3072]
    assert ledger.estimated_calls == 1 and ledger.used == 3102


def test_reasoning_receives_the_quoted_utterance_under_its_original_author():
    case = logic_eval.scenario('reference','B','dev')
    p = logic_eval.prepare(case,'deployed_glm')
    view = glm_reply.snapshot(p.messages,glm_reply.MODEL,p.messages[0]['content'],p.controller)
    material = glm_reply.addressed_material(view)
    current = material['提问者的原始消息']
    assert current['正文'] == case.case['current']
    assert current['引用内容'][0]['发言'] == case.case['history'][1]['text']
    assert current['引用内容'][0]['发言者'] == case.case['history'][1]['name']
    assert '实际提及' not in current


def test_selected_tool_keeps_host_contract_and_group_ownership():
    session = []
    seen = []
    full_description = "执行群操作。操作受本群权限约束。"

    async def provider(messages, schemas, **kwargs):
        seen.append(messages)
        return native_chat.Turn(True, message={"role":"assistant","content":'{"tool":"local_action","args":{}}'}, output_tokens=10)

    schema = {"type":"function","function":{"name":"local_action","description":full_description,
              "parameters":{"type":"object","properties":{},"required":[]}}}
    view = glm_reply.View({"实际提及":[]}, {}, {"机器人账号":"self"}, "角色", "本轮实际宿主约束")
    turn = asyncio.run(glm_reply.complete(session, [schema], view=view, config=config(),
        allow_tools=True, provider=provider))
    assert turn.message["tool_calls"][0]["function"]["name"] == "local_action"
    assert full_description in seen[0][1]["content"]
    assert view.policy in seen[0][0]["content"]
    assert len(seen) == 1


def test_real_group_queue_uses_the_same_admitted_glm_view(monkeypatch):
    from test_conversation_controller_runtime import configure
    from test_direct_reply_inflight import make_at_event
    from test_reply_actions import GROUP

    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, "CONVERSATION_CANDIDATE_STAGE", "context")
    monkeypatch.setattr(bridge, "GLM_RESOLVED_REPLY_ENABLED", True)
    monkeypatch.setattr(bridge, "direct_model_for_group", lambda *a, **kw: glm_reply.MODEL)
    monkeypatch.setattr(bridge, "direct_text_http_config_for_group", lambda *a, **kw: {
        "model":glm_reply.MODEL, "base_url":"https://invalid.test", "api_key_env":"NATIVE_TEST_KEY"})
    requests, deliveries = [], []
    replies = iter([{"result":"接话"}, {"options":["收到。"]}, {"answer":"收到。"}])

    async def complete(messages, schemas, **kwargs):
        requests.append(json.loads(messages[1]["content"]))
        return native_chat.Turn(True, message={"role":"assistant","content":json.dumps(next(replies))}, output_tokens=10)

    async def send(group, message):
        deliveries.append((group,message))
        return {"status":"ok","data":{"message_id":62}}

    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, {
        "event":make_at_event(message_id=51), "user_text":"看看", "trigger":"at"}))
    assert result["replied"] and len(deliveries) == 1
    assert len(requests) == 3 and requests[0]["当前"]["必须回应"]
    assert "收到。" in json.dumps(deliveries[0][1], ensure_ascii=False)


def test_current_without_a_date_header_and_extra_platform_fields():
    from dataclasses import replace
    case = logic_eval.dataset("dev")[0]
    p = logic_eval.prepare(case, "deployed_glm")
    original = next(r for r in p.controller.view_sources if r.slot == "current_message")
    current = replace(original, content=original.content.splitlines()[-1])
    p.controller.view_sources = tuple(current if r is original else r for r in p.controller.view_sources)
    note = {"provider_extension": {"id": "opaque", "description": "额外资料"}}
    messages = [p.messages[0], {"role": "user", "content": current.content},
                {"role":"user", "content":json.dumps(note)}]
    view = glm_reply.snapshot(messages, glm_reply.MODEL, messages[0]["content"], p.controller)
    assert view.question["本轮原话"] == case.case["current"]
    assert glm_reply.addressed_material(view)["平台附注"] == [note]


def test_optional_turn_decides_participation_before_requesting_sources():
    case = logic_eval.scenario('participation', 'B', 'dev')
    prepared = logic_eval.prepare(case, 'deployed_glm')
    seen = []

    async def provider(messages, schemas, **kwargs):
        seen.append(json.loads(messages[1]['content'])['可用工具'])
        return native_chat.Turn(True, message={'role': 'assistant', 'content':
            json.dumps({'tool': 'skip_reply', 'args': {}})}, output_tokens=8)

    row, _ = asyncio.run(chat.evaluate(case.case, prepared, config(), complete=provider,
        runtime_glm=True, sandbox_factory=lambda c, p: logic_eval.FixtureTools(case, p)))
    assert list(map(set, seen)) == [{'choose_delivery', 'skip_reply'}]
    assert row['decision'] == 'silence' and not row['tools'] and not row['messages']


def test_native_text_binding_uses_the_same_public_answer_and_preserves_schema():
    case = logic_eval.dataset('dev')[0]
    p = logic_eval.prepare(case, 'deployed_glm')
    view = glm_reply.snapshot(p.messages, glm_reply.MODEL, p.messages[0]['content'], p.controller)
    parameter = {'type': 'integer', 'minimum': 1, 'description': '取自本轮目录'}
    schema = {'type': 'function', 'function': {'name': 'check_item', 'description': '核对一项',
              'parameters': {'type': 'object', 'properties': {'item': parameter}, 'required': ['item']}}}
    seen = []

    async def provider(messages, schemas, **settings):
        seen.append(messages)
        if not schemas and len(seen) == 1:
            advert = json.loads(messages[1]['content'])['可用工具']['check_item']
            assert advert['参数']['item'] == parameter
            body = json.dumps({'tool': 'check_item', 'args': {}})
        elif schemas:
            body = '待核实的草稿'
        else:
            body = json.dumps({'options': ['已核对。'], 'answer': '已核对。'})
        return native_chat.Turn(True, message={'role': 'assistant', 'content': body}, output_tokens=5)

    turn = asyncio.run(glm_reply.complete(p.messages, [schema], view=view, config=config(),
        allow_tools=True, provider=provider))
    assert turn.message['content'] == '已核对。'
    assert turn.output_tokens == 20 and len(seen) == 4


def test_model_followup_keeps_the_subject_it_selected_after_delivery():
    from qq_hermes_bridge import text_sending

    view = glm_reply.View({'实际提及': []}, {}, {}, '')
    calls = []

    async def provider(messages, schemas, **kwargs):
        calls.append(messages)
        return native_chat.Turn(True, message={'role': 'assistant', 'content':
            json.dumps({'result': '另一个文件也收到了。'})}, output_tokens=8)

    turn = asyncio.run(glm_reply.complete([], text_sending.schemas(), view=view, config=config(),
        allow_tools=True, provider=provider))
    assert len(calls) == 1
    assert turn.message['content'] == '另一个文件也收到了。'


def test_source_literals_come_from_content_and_not_directory_keys():
    material = {'已知材料': [{'发言者': '成员甲', '账号': '目录标识', '发言': '外壳是墨绿色。'},
                         {'图像观察': {'images': {'1': '标签写着山茶。'}}}]}
    assert glm_reply.observed_value('墨绿色', material)
    assert glm_reply.observed_value('山茶', material)
    assert not glm_reply.observed_value('目录标识', material)
    assert not glm_reply.observed_value('images', material)


def test_lower_temperature_is_only_sent_when_requested(monkeypatch):
    import httpx
    from dataclasses import replace

    monkeypatch.setenv("GLM_REPLY_TEST_KEY", "synthetic")
    cfg = replace(config(), base_url="https://example.invalid/v1", api_key_env="GLM_REPLY_TEST_KEY")
    bodies = []

    def receive(request):
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "收到"}, "finish_reason": "stop"}]})

    async def run():
        transport = httpx.MockTransport(receive)
        for settings in ({"temperature": 0.1}, {}):
            result = await native_chat.complete([{"role": "user", "content": "在吗"}], [],
                config=cfg, transport=transport, **settings)
            assert result.ok

    asyncio.run(run())
    assert bodies[0]["temperature"] == 0.1
    assert "temperature" not in bodies[1]
