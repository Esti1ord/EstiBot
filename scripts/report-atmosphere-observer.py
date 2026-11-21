#!/usr/bin/env python3
"""Aggregate local observer traces without exposing messages or model notes."""
import argparse
from collections import Counter
import json
from pathlib import Path
import statistics


def summarize(records, thresholds):
    counts = Counter()
    selected = Counter()
    durations = []
    for record in records:
        if record.get('stage') != 'atmosphere_observation':
            continue
        data = record.get('data', {})
        counts['attempts'] += 1
        if data.get('status') != 'observed':
            counts['failed'] += 1
            continue
        counts['observed'] += 1
        counts['configured_candidates'] += int(data.get('candidate') is True)
        counts['changed_during_call'] += int(data.get('new_messages_during_call', 0) > 0)
        durations.append(data['duration_ms'] / 1000)
        value = data['observation']
        if value['point'] and value['anchor'] and value['urge'] > 0:
            for threshold in thresholds:
                selected[str(threshold)] += value['urge'] >= threshold
    return {'counts': dict(counts), 'candidates_by_threshold': {str(t): selected[str(t)] for t in thresholds},
            'median_seconds': statistics.median(durations) if durations else None,
            'scope': 'retained local traces; candidates are not sent replies'}


def records(root, group):
    directories = [root / str(group)] if group else [p for p in root.iterdir() if p.name.isdecimal() and p.is_dir()]
    for directory in directories:
        for path in directory.glob('chain.jsonl*'):
            if not path.is_file() or path.name.endswith('.lock'):
                continue
            with path.open() as stream:
                for line in stream:
                    try:
                        yield json.loads(line)
                    except ValueError:
                        continue  # A concurrent writer can leave a partial last line.


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path('logs/reply_traces'))
    parser.add_argument('--group',type=int)
    parser.add_argument('--thresholds',type=int,nargs='+',default=[50,70,85])
    args=parser.parse_args()
    if any(not 0<=n<=100 for n in args.thresholds):
        parser.error('thresholds must be in 0..100')
    print(json.dumps(summarize(records(args.root,args.group),args.thresholds),ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
