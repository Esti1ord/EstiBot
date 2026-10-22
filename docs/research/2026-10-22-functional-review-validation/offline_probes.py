"""Synthetic, offline reproduction of functional-review claims (no product edits)."""
import asyncio
from collections import deque
from dataclasses import replace
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import threading
import time
from unittest.mock import patch

ROOT = Path(os.environ.get('QQ_HERMES_REVIEW_ROOT', Path.cwd())).resolve()
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
runpy.run_path(str(ROOT / 'tests/conftest.py'))
import httpx
from qq_hermes_bridge import (context_store, group_files, prompt_time, chat_archive,
    memory_tools, background_facts_repository, prompt_rollout_runtime, page_fetch,
    image_recovery, media, vision, native_chat, answer_agent, profiles, reply_images)
from qq_hermes_bridge.search.stack import build_v2_stack
from qq_hermes_bridge.episodic_memory_contracts import EpisodeProjectionState as State, EpisodeRelation as Rel
from qq_hermes_bridge.episodic_memory_host_projector import build_host_projection_skeleton
from qq_hermes_bridge.background_facts_adapters import query_from_conversation_frame
from qq_hermes_bridge.background_facts_contracts import FactLearningCandidate
from qq_hermes_bridge.background_facts_service import BackgroundFactService, BackgroundFactCoordinator, BackgroundFactPolicy, LearnBatchResult
results = {}

def record(name, fn):
    try:
        results[name] = fn()
    except Exception as exc:
        results[name] = {'probe_error': type(exc).__name__, 'detail': str(exc)[:120]}

def search_missing_assist():
    config = runpy.run_path('tests/test_search_runtime_v2_integration.py')['_config']()
    with patch.dict(os.environ, {'TEST_TAVILY_KEY': 'invented-primary', 'TEST_ANYSEARCH_KEY': ''}):
        stack = build_v2_stack(config)
    return {'available': stack.available, 'primary_constructed': stack.primary is not None, 'fetcher_constructed': stack.fetcher is not None}
record('H1', search_missing_assist)

def provider_budget_contract():
    import pytest
    test = runpy.run_path('tests/test_text_transport_http.py')['test_naturalness_direct_budget_caps_primary_fallback_and_retry_at_two_provider_calls']
    with pytest.MonkeyPatch.context() as monkeypatch:
        test(monkeypatch)
    return {'existing_two_call_and_safe_reply_test': 'passed'}
record('M3', provider_budget_contract)

def projection_states():
    fixture = runpy.run_path('tests/test_episodic_memory_projection.py')['prepared_episode']
    with tempfile.TemporaryDirectory(prefix='review-projection-') as directory:
        _, repo, _, work, _ = fixture(Path(directory))
        out = {}
        for state in (State.REJECTED, State.ERROR):
            out[state.value + '_pending'] = repo.set_projection_state(work.episode_key, State.PENDING)
            out[state.value + '_set'] = repo.set_projection_state(work.episode_key, state)
            out[state.value + '_candidate_count'] = len(repo.projection_candidates())
        out['manual_reset'] = repo.set_projection_state(work.episode_key, State.PENDING)
        out['pending_candidate_count'] = len(repo.projection_candidates())
        return out
record('H2', projection_states)

def long_corrections():
    snapshot = runpy.run_path('tests/test_episodic_memory_host_projector.py')['_snapshot']
    turns = [('已经确定巡检牌采用青色底板。', Rel.SEED)]
    turns += [(f'更正一下，巡检牌改成第{i}种底板。', Rel.CORRECTION) for i in range(1, 10)]
    try:
        build_host_projection_skeleton(snapshot(*turns))
        return {'raised': False}
    except ValueError as exc:
        return {'raised': True, 'error': str(exc)}
record('M10', long_corrections)

def pending():
    marker = context_store.make_bot_pending_reply_item('invented question', bot_id='999', max_chars=100)
    messages = deque([marker, {'role': 'user', 'text': 'invented later message'}])
    removed = context_store.drop_last_bot_pending_reply(101, target_group_id=102,
        recent_messages_for_group_fn=lambda _: messages, legacy_recent_messages=deque())
    return {'removed': removed, 'marker_remains': marker in messages}
record('M1', pending)

async def redirect():
    calls = []
    def handler(request):
        calls.append('GET')
        return httpx.Response(302, headers={'location': 'https://example.com/new'})
    async def resolve(_):
        calls.append('resolve')
        return {'status': 'ok', 'retcode': 0, 'data': {'url': 'https://example.com/new'}}
    result = await image_recovery.fetch_image_with_recovery(media.MediaRef(0, 'image', file_id='invented-image', url='https://example.com/old'),
        resolve=resolve, timeout=1, transport=httpx.MockTransport(handler), onebot_http_url='http://127.0.0.1:3000', max_bytes=10000, allowed_content_types={'image/png'})
    return {'error': result.error, 'calls': calls}
record('M2', lambda: asyncio.run(redirect()))
record('M4', lambda: {'valid': prompt_rollout_runtime.load_rollout_settings({'PROMPT_RENDERER': 'transcript_v1'}).policy.valid})

def persona():
    with tempfile.TemporaryDirectory(prefix='review-persona-') as directory:
        base = Path(directory)
        (base/'101').mkdir()
        (base/'101/persona.md').write_text('invented old persona')
        override = base/'override.md'
        override.write_text('invented new persona')
        candidate = lambda gid: group_files.persona_file_for_group(gid, group_config_dir=base, target_group_id=101,
            persona_file=override, default_persona_file=base/'default.md', default_group_config_dir=base/'default')
        actual = group_files.persona_file_for_prompt(101, target_group_id=101, people_file=base/'people.md',
            persona_file=override, default_people_file=base/'people.md', default_persona_file=base/'default.md', persona_file_for_group_fn=candidate)
        return {'group_helper_uses_override': candidate(101) == override, 'prompt_helper_uses_override': actual == override}
record('M5', persona)
record('M6', lambda: {'uses_utc_date': '今天=2026-10-21' in prompt_time.current_date_context(datetime(2026,10,21,18,tzinfo=timezone.utc)),
    'message_label_date': prompt_time.message_time_label(datetime(2026,10,21,18,tzinfo=timezone.utc).timestamp())[:10]})

async def thread_overlap():
    service = object.__new__(BackgroundFactService)
    service.policy = BackgroundFactPolicy(batch_window_seconds=0, extraction_timeout_seconds=.02, max_batch_turns=1)
    lock = threading.Lock()
    active = maximum = completed = 0
    def learn(_):
        nonlocal active, maximum, completed
        with lock:
            active += 1
            maximum = max(maximum, active)
        time.sleep(.12)
        with lock:
            active -= 1
            completed += 1
        return LearnBatchResult('stored')
    service.learn_batch = learn
    coordinator = BackgroundFactCoordinator(service, enabled=True, allowed_group_ids=frozenset())
    for index in range(2):
        coordinator.schedule(FactLearningCandidate(101, f't{index}', 'p1', 'invented', f'invented {index}', time.time()))
    await asyncio.sleep(.21)
    return {'max_concurrent_same_group': maximum, 'completed_after_timeout': completed, 'counters': coordinator.health()['counters']}
record('M7', lambda: asyncio.run(thread_overlap()))

def long_frame():
    build = runpy.run_path('tests/test_dialogue_frame.py')['build_frame']
    frame = build(prompt_user_text='a'*1201)
    try:
        query_from_conversation_frame(frame, opaque_key=lambda *args: 'invented-key')
        return {'raised': False}
    except ValueError:
        return {'raised': True}
record('M8', long_frame)

async def last_empty():
    calls = 0
    async def complete(*_):
        nonlocal calls
        calls += 1
        if calls < 3:
            return native_chat.Turn(True, {'role': 'assistant', 'content': '', 'tool_calls': [{
                'id': f'c{calls}', 'type': 'function', 'function': {'name': 'web_search', 'arguments': '{"query":"invented"}'}}]})
        return native_chat.Turn(False, reason='empty_answer')
    async def execute(*_): return 'invented evidence'
    result = await answer_agent.run([{'role':'user','content':'invented question'}], tools=answer_agent.TOOLS,
        complete=complete, execute=execute, accept=bool, repair=lambda _: 'repair', max_rounds=2)
    return {'calls': calls, 'reason': result.reason, 'has_body': bool(result.text)}
record('M13', lambda: asyncio.run(last_empty()))
record('L-memory-OR', lambda: {repr(q): memory_tools.matches('unrelated', q) for q in ('OR','foo OR','foo OR ',' OR foo','-','')})
record('L-archive-zone', lambda: {'tz_aware': datetime.fromisoformat(chat_archive._timestamp(1_800_000_000, lambda: datetime.now(timezone.utc))[0]).tzinfo is not None})
record('L-CJK', lambda: {'tokens': background_facts_repository.lexical_tokens('虚构航标板安排')})
record('L-page-short', lambda: {'legacy_excerpt': page_fetch.extract_relevant_text('<p>invented short</p>', 'invented'),
    'readable_excerpt': page_fetch.extract_readable_text('<p>invented short</p>')[0]})
record('L-vision-cap', lambda: {'max': 3, 'actual': len(vision.clip_result('abcdef', 3))})
record('L-profile', lambda: {'matched_unrelated_id': '12345' in profiles.extract_person_profile('123', '', people_text='## 12345\n- 昵称：三月\n虚构资料'),
    'matched_unrelated_nickname': '12345' in profiles.extract_person_profile('', '月', people_text='## 12345\n- 昵称：三月\n虚构资料')})

def history_iso_dispatch():
    class History:
        def execute(self, action): return 'delegated ISO: ' + action['before']
    tools = memory_tools.MemoryTools(None, object())
    tools._history = History()
    return {'result': tools.execute({'action':'search_history','query':'invented','before':'2026-10-22T12:00:00+08:00'})}
record('L-history-ISO', history_iso_dispatch)

def image_index():
    image = reply_images.Image(media.MediaRef(0, 'image', file_id='message:1:0'), '1', '201', 'invented', 'recent', True, 0)
    restored = reply_images.restore(image, {'status':'ok','retcode':0,'data':{
        'group_id':101,'message_id':'1','user_id':'201','message_type':'group',
        'message':[{'type':'record','data':{'file':'invented-audio'}},{'type':'image','data':{'file':'invented-image'}}]}},101)
    return {'restored_type': restored.type if restored else None}
record('L-image-index', image_index)

def iso_boundary_contract():
    from qq_hermes_bridge.history_query import HistoryTools
    owner = object.__new__(HistoryTools)
    owner.now = datetime(2026,10,22,tzinfo=timezone.utc).timestamp()
    date_end = owner._time_range({'before':'2026-10-21'})[1]
    instant_end = owner._time_range({'before':'2026-10-21T00:00:00'})[1]
    return {'date_end_minus_exact_midnight_seconds': round(date_end-instant_end,3)}
record('L-before-boundary', iso_boundary_contract)

Path('/tmp/qq-hermes-review-probes.json').write_text(json.dumps(results, ensure_ascii=False, indent=2))
print(json.dumps(results, ensure_ascii=False, indent=2))
