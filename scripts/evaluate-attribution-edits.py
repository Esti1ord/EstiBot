#!/usr/bin/env python3
"""Compare each saved synthetic draft to one source-aware editing pass."""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path
import random
import sys
import time

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from qq_hermes_bridge import attribution_ablation as ab, config_utils, glm_chat_eval as ev
from qq_hermes_bridge import model_client, model_routing, reply_compression

PANELS = {
    'ordinary': ('attribution-continuation-v1', 'continuation'),
    'ordinary_confirm': ('attribution-continuation-confirm-v1', 'continuation_confirm'),
    'paired': ('speaker-blocks-v1-paired_jokes', 'paired_jokes'),
    'paired_confirm': ('speaker-blocks-v1-paired_jokes_confirm', 'paired_jokes_confirm'),
    'new': ('speaker-blocks-validation-v1', 'peer_validation'),
}


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    jobs = []
    digest = {}
    for panel, (directory, split) in PANELS.items():
        original = root / 'logs' / directory
        fixture = root / f'tests/fixtures/attribution_{split}.json'
        suite = ev.load_suite(fixture)
        manifest = json.loads((original / 'manifest.json').read_text())
        assert manifest['synthetic_only'] and manifest['suite_sha256'] == hashlib.sha256(fixture.read_bytes()).hexdigest()
        cases = {c['id']: c for c in suite['cases']}
        results = (original / 'results.json').read_bytes()
        digest[panel] = hashlib.sha256(results).hexdigest()
        for row in json.loads(results):
            if row['arm'] == 'directory_names':
                jobs.append((panel, row, suite, cases[row['case']]))
    random.Random(20261213).shuffle(jobs)
    args.output.mkdir(parents=True, exist_ok=False)
    ev.write_json(args.output / 'manifest.json', {'live': args.live, 'planned': len(jobs), 'source_runs': digest,
        'seed': 20261213, 'drafts': [p + '/' + r['run_id'] for p, r, _, _ in jobs]})
    if not args.live:
        return
    config_utils.load_dotenv(root / '.env')
    route = model_routing.load_model_routing_config()
    if 'glm' not in route.primary_model.lower():
        raise ValueError('configured_primary_is_not_glm')
    config = model_client.OpenAICompatibleTextConfig(route.primary_base_url, route.primary_model,
        route.primary_api_key_env, route.direct_primary_timeout_seconds or route.direct_timeout_seconds,
        max_output_tokens=route.direct_max_output_tokens)
    slots = asyncio.Semaphore(2)
    output = []
    async def job(panel, row, suite, case):
        async with slots:
            prepared = ev.prepare(suite, case)
            adapter = ab.Adapter('directory_names', prepared)
            context = {'current_author': adapter.current_author, 'quoted': list(prepared.controller.targets.quoted_message_ids),
                       'messages': adapter.records}
            draft = '\n\n'.join(m['text'] for m in row['messages'])
            start = time.monotonic()
            result = await reply_compression.compress(case['current'], draft, config=config, accept=bool,
                source_context=context) if draft else reply_compression.Compression('', 'no_draft')
            output.append(dict(panel=panel, run_id=row['run_id'], case=case['id'], draft=draft, reply=result.text,
                               outcome=result.outcome, seconds=round(time.monotonic() - start, 3), tokens=result.output_tokens))
            ev.write_json(args.output / 'results.json', output)
    await asyncio.gather(*(job(*j) for j in jobs))


if __name__ == '__main__':
    asyncio.run(main())
