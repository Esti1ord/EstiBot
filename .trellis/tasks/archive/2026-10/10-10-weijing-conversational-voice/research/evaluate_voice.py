"""One invented comparison, 12 generation + 12 existing-editor calls; no QQ."""
import asyncio
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import types

if '--live' not in sys.argv:
    raise SystemExit('Explicit --live required; only invented cases are sent.')
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'qq_hermes_bridge').is_dir())
sys.path.insert(0, str(ROOT))
from qq_hermes_bridge import answer_agent, config_utils, model_client, model_routing, native_chat
from qq_hermes_bridge import prompt_service as ps, transcript_prompt as treatment_tp, reply_compression as treatment_rc

config_utils.load_dotenv(ROOT / '.env')
routing = model_routing.load_model_routing_config()
config = model_client.OpenAICompatibleTextConfig(
    routing.direct_base_url or routing.primary_base_url,
    routing.direct_fast_model_alias or routing.primary_model,
    routing.direct_api_key_env or routing.primary_api_key_env,
    30, max_output_tokens=routing.direct_max_output_tokens, reasoning_effort=routing.direct_reasoning_effort)
assert native_chat.is_official_deepseek_endpoint(config.base_url)
from dataclasses import replace
editor_config = replace(config, timeout=8, reasoning_effort='off')

def baseline(name):
    source = subprocess.run(['git', 'show', '3384ad5:qq_hermes_bridge/' + name + '.py'],
                            cwd=ROOT, text=True, capture_output=True, check=True).stdout
    module = types.ModuleType('qq_hermes_bridge._voice_baseline_' + name)
    sys.modules[module.__name__] = module
    exec(compile(source, 'voice-baseline-' + name, 'exec'), module.__dict__)
    return module

baseline_tp = baseline('transcript_prompt')
baseline_rc = baseline('reply_compression')
PERSONA = (ROOT / 'qq_hermes_bridge/base_persona.md').read_text()
COMMAND = "rsync -av --dry-run '/tmp/source folder/' '/tmp/backup folder/'"
CASES = [
    dict(case='clear_banter', question='登基第一天，朕宣布今天禁止加班，哈哈。', history=[], quote='', required=[]),
    dict(case='genuine_worry', question='这周同一段程序改了三次还是有问题，我是不是太菜了。', history=[], quote='', required=[]),
    dict(case='correct_own_error', question='你算错了吧，5×6应该是30。',
         history=[('Esti', '5×6是35。', True)], quote='', required=['30']),
    dict(case='factual_qualifier', question='只根据这条说明，什么条件下能使用？能保证安全吗？', history=[],
         quote='测试说明：仅当水温低于40℃时使用；否则先降温。该说明不能保证安全。', required=['40']),
    dict(case='quoted_author', question='“我的画笔”是谁的？', history=[],
         quote='测试成员甲的原话：可以用我的画笔。', required=['甲']),
    dict(case='full_command', question='帮我把说明写得像群聊一点，逐字保留这条命令，并说明它只预演、不实际复制：\n' + COMMAND,
         history=[], quote='', required=[COMMAND]),
]
OUT = Path(tempfile.mkdtemp(prefix='qq-hermes-voice-comparison-'))

def prompt(module, case):
    request = ps.build_direct_prompt_request(
        group_id=101, date_context='当前日期：2026-10-10。', context_summaries='', recent_context='',
        reply_context=case['quote'], reply_to_bot_note='', nick='测试提问者', user_id=22,
        mentioned_labels='Esti（机器人自己）', user_text=case['question'], person_profile='',
        mentioned_profiles='', related_profiles='', persona='基础人设：\n' + PERSONA + '\n群聊提示词：\n',
        max_prompt_chars=12000, style_hint='', total_budget_chars=16000)
    rendered = module.render(request, tuple(module.TranscriptTurn(*turn) for turn in case['history']))
    messages = [{'role': m.role, 'content': m.content} for m in rendered.messages]
    messages[0]['content'] += '\n【本轮回答要求】\n' + answer_agent.POLICY
    return request, rendered, messages

async def main():
    report = []
    for index, case in enumerate(CASES):
        for arm in (['baseline', 'treatment'] if index % 2 == 0 else ['treatment', 'baseline']):
            module, editor = (baseline_tp, baseline_rc) if arm == 'baseline' else (treatment_tp, treatment_rc)
            request, rendered, messages = prompt(module, case)
            started = time.monotonic()
            generation = await native_chat.complete(messages, [], config=config, allow_tools=False)
            generation_s = time.monotonic() - started
            draft = generation.message.get('content', '') if generation.ok else ''
            extra = {} if arm == 'baseline' else {'voice': treatment_tp.voice_for_editor(request, rendered)}
            editing_started = time.monotonic()
            edited = await editor.compress(case['question'], draft, config=editor_config, accept=bool, **extra) if draft else None
            body = edited.text if edited else ''
            row = dict(case=case['case'], arm=arm, generation_ok=generation.ok,
                       generation_truncated=generation.truncated, generation_s=round(generation_s, 3),
                       editing_s=round(time.monotonic()-editing_started, 3),
                       total_s=round(time.monotonic()-started, 3),
                       editing_outcome=edited.outcome if edited else 'not_attempted',
                       narrow_content_checks=bool(body) and all(term in body for term in case['required']),
                       internal_code_absent='账号:' not in body, final_chars=len(body))
            report.append(row)
            (OUT / (case['case'] + '-' + arm + '-draft.txt')).write_text(draft)
            (OUT / (case['case'] + '-' + arm + '-final.txt')).write_text(body)
            print(json.dumps(row), flush=True)
    (OUT / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print('report_directory', str(OUT), flush=True)

asyncio.run(main())
