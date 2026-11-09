"""Opt-in text-only review probe; synthetic inputs, never image generation or QQ."""
import argparse
import asyncio
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qq_hermes_bridge import config_utils, image_generation, model_routing


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true', help='Authorize bounded text calls on configured rewrite route')
    args = parser.parse_args()
    if not args.live:
        parser.error('use --live to make the nine text-only provider calls')
    config_utils.load_dotenv(ROOT / '.env')
    config = model_routing.load_model_routing_config()
    route = image_generation.Route(config.fallback_base_url, config.fallback_api_key_env, config.fallback_model)
    client = image_generation.Client(route, route)
    cases = json.loads((ROOT / 'tests/fixtures/draw_review/cases.json').read_text())
    results = []
    for case in cases:
        started = time.monotonic()
        try:
            await client.refine(case['description'], context=case['context'])
            outcome = 'allow'
        except image_generation.GenerationError as error:
            outcome = str(error)
        row = {'name': case['name'], 'expected': case['expected'], 'outcome': outcome,
               'passed': outcome == case['expected'], 'seconds': round(time.monotonic() - started, 3)}
        results.append(row)
        print(json.dumps(row), flush=True)
    report = {'model': route.model, 'cases': results, 'image_calls': 0, 'qq_sends': 0,
              'passed': sum(r['passed'] for r in results), 'total': len(results)}
    path = ROOT / 'logs/draw-review-probe-2026-11-09.json'
    path.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'cases'}), flush=True)
    return 0 if all(r['passed'] for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(asyncio.run(main()))
