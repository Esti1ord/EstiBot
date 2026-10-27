#!/usr/bin/env python3
"""Compare exact scan and local FTS candidates; emit aggregates only.

An optional database is opened read-only and copied into RAM. No archive changes,
external providers, chat output or on-disk private copies are made.
"""
from __future__ import annotations

import argparse
import json
import hashlib
from pathlib import Path
import sqlite3
import statistics
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qq_hermes_bridge import chat_archive, history_lexical, history_query


def benchmark(database=None, rows=72000, repeats=5):
    connection = sqlite3.connect(':memory:')
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA temp_store=MEMORY')
    if database:
        with sqlite3.connect(Path(database).resolve().as_uri()+'?mode=ro', uri=True) as source:
            source.backup(connection)
    else:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)/'archive'
            root.mkdir(mode=0o700)
            (root/'101').mkdir(mode=0o700)
            config = chat_archive.config_from_values('true','jsonl',str(root),'12000')
            source = history_query.HistoryIndex(config, 101)._open()
            source.backup(connection)
            source.close()
        data = []
        for i in range(rows):
            text = f'日常讨论第{i}条，今天继续聊游戏和天气。'
            if i % 18000 == 0:
                text += '采购计划，测试新的模型。'
            data.append((f'h{i}',f'fp{i}','2026-10/2026-10-01.jsonl',i,'2026-10-01',
                         '22','合成作者',str(i),'inbound',text,'["text"]',i))
        connection.executemany('INSERT INTO messages VALUES (?,?,?,?,?,?,?,?,?,?,?,?)', data)
        connection.commit()
    connection.create_function('casefold',1,lambda s:str(s or '').casefold(),deterministic=True)
    before_bytes = connection.execute('PRAGMA page_count').fetchone()[0]*connection.execute('PRAGMA page_size').fetchone()[0]
    start = time.perf_counter()
    assert history_lexical.install(connection), 'FTS5 unavailable'
    while not history_lexical.ready(connection):
        history_lexical.refresh(connection, select=history_query.HistoryTools._select(),
                                text=history_query.HistoryTools._text, seconds=1)
    build_seconds = time.perf_counter()-start
    after_bytes = connection.execute('PRAGMA page_count').fetchone()[0]*connection.execute('PRAGMA page_size').fetchone()[0]
    history = history_query.HistoryTools(chat_archive.ChatArchive(chat_archive.ArchiveConfig()), 101,
        keyer=lambda group, kind, value: hashlib.sha256(value.encode()).hexdigest())
    results = []
    for label, query in [('two_char','采购'),('common','测试'),('model','模型'),
                         ('no_match','历史检索试验不存在的词')]:
        base = history_query.HistoryTools._select()+" AND instr(casefold(m.name || ' ' || "+history_query.HistoryTools._body_sql()+"),?)>0"
        candidate = history_lexical.expression([[query]])
        control, treatment, tool_control, tool_treatment = [], [], [], []
        for i in range(repeats):
            values = {}
            for mode in (('scan','indexed') if i%2 == 0 else ('indexed','scan')):
                sql = base + (' AND '+history_lexical.CANDIDATE_CLAUSE if mode=='indexed' else '')
                params = (query,candidate) if mode=='indexed' else (query,)
                started = time.perf_counter()
                found = connection.execute(sql,params).fetchall()
                elapsed = (time.perf_counter()-started)*1000
                (treatment if mode=='indexed' else control).append(elapsed)
                values[mode] = {row['ref'] for row in found}
            assert values['scan']==values['indexed'], 'candidate recall mismatch'
            pages = {}
            for mode in (('scan','indexed') if i%2 == 0 else ('indexed','scan')):
                history.cursors.clear()  # Each arm starts an equivalent tool session.
                history.index.lexical_ready = mode == 'indexed'
                started = time.perf_counter()
                pages[mode] = json.dumps(history._search(connection, {'query':query}, frozenset()),
                                        ensure_ascii=False)
                elapsed = (time.perf_counter()-started)*1000
                (tool_treatment if mode=='indexed' else tool_control).append(elapsed)
            assert pages['scan']==pages['indexed'], 'tool page mismatch'
        results.append({'probe':label,'matches':len(values['scan']),
                        'scan_median_ms':round(statistics.median(control),3),
                        'indexed_median_ms':round(statistics.median(treatment),3),
                        'page_scan_median_ms':round(statistics.median(tool_control),3),
                        'page_indexed_median_ms':round(statistics.median(tool_treatment),3)})
    result = {'dataset':'local_readonly_snapshot' if database else 'invented',
              'indexed_messages':connection.execute('SELECT count(*) FROM messages').fetchone()[0],
              'repeats':repeats,'build_seconds':round(build_seconds,3),
              'database_growth_mb':round((after_bytes-before_bytes)/1024**2,3),
              'parity':True,'probes':results}
    connection.close()
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', type=Path)
    parser.add_argument('--rows', type=int, default=72000)
    parser.add_argument('--repeats', type=int, default=5)
    args=parser.parse_args()
    if args.rows < 1 or args.repeats < 1:
        parser.error('rows and repeats must be positive')
    print(json.dumps(benchmark(args.database,args.rows,args.repeats),ensure_ascii=False,indent=2))
