"""Acceleration must be observationally equivalent to an authoritative scan."""
from contextlib import closing
import json
import sqlite3

import pytest

from qq_hermes_bridge import history_lexical, history_query
from test_history_query import NOW, add, run, setup


@pytest.mark.parametrize('query', [
    '采购', '采购 AND 计划', '采购 OR 鼠标', '采购 -明天', '"new keyboard"',
    '"OR"', 'STRASSE', '🙂🚀', 'a_b%', '"键 盘"', '甲', '-采购', '采购 OR 甲', '',
    'abcde', '不存在', '"甲 采购"',
])
def test_index_equals_scan_including_unicode_boolean_and_literal_syntax(tmp_path, monkeypatch, query):
    archive, _, _, tool = setup(tmp_path)
    for i, text in enumerate(['采购计划 new keyboard', '明天采购', 'Straße 🙂🚀 a_b%',
                              '键 盘 OR', 'ab bc cd de', 'abcde', '鼠标', '甲']):
        add(archive, text, mid=i+1, when=NOW-100+i)
    indexed = run(tool, query=query, limit=2)
    assert tool._history.index.lexical_ready
    indexed_rows = list(indexed['results'])
    while indexed['next_cursor']:
        indexed = run(tool, cursor=indexed['next_cursor'])
        indexed_rows.extend(indexed['results'])
    monkeypatch.setattr(history_lexical, 'expression', lambda branches: None)
    scanned = run(tool, query=query, limit=50)
    assert indexed_rows == scanned['results']


def test_pending_initial_build_and_incremental_updates_never_hide_matches(tmp_path, monkeypatch):
    archive, _, _, tool = setup(tmp_path)
    add(archive, '旧的采购')
    refresh = history_lexical.refresh
    monkeypatch.setattr(history_lexical, 'refresh', lambda *a, **kw: 0)
    assert len(run(tool, query='采购')['results']) == 1
    assert not tool._history.index.lexical_ready
    monkeypatch.setattr(history_lexical, 'refresh', refresh)
    run(tool)
    assert tool._history.index.lexical_ready
    add(archive, '新采购', mid=2)
    monkeypatch.setattr(history_lexical, 'refresh', lambda *a, **kw: 0)
    assert len(run(tool, query='采购')['results']) == 2
    assert not tool._history.index.lexical_ready
    monkeypatch.setattr(history_lexical, 'refresh', refresh)
    assert len(run(tool, query='采购')['results']) == 2
    assert tool._history.index.lexical_ready


def test_unsupported_sqlite_preserves_scan(tmp_path, monkeypatch):
    monkeypatch.setattr(history_lexical.sqlite3, 'sqlite_version_info', (3, 42, 0))
    archive, _, _, tool = setup(tmp_path)
    add(archive, '采购计划')
    assert len(run(tool, query='采购')['results']) == 1
    assert not tool._history.index.lexical_available


def test_source_and_supplement_changes_remove_old_terms(tmp_path):
    archive, _, _, tool = setup(tmp_path)
    add(archive, '前文。'*5000+'原来北门')
    assert len(run(tool, query='北门')['results']) == 1
    details = next(archive.config.root.glob('101/*/*.details'))
    row = json.loads(details.read_text())
    row['text'] = '现在南门'
    details.write_text(json.dumps(row, ensure_ascii=False)+'\n')
    assert run(tool, query='北门')['results'] == []
    assert len(run(tool, query='南门')['results']) == 1
    details.unlink()
    assert run(tool, query='南门')['results'] == []
    source = next(archive.config.root.glob('101/*/*.jsonl'))
    source.unlink()
    assert run(tool)['results'] == []
    with sqlite3.connect(tool._history.index.path) as c:
        assert c.execute('SELECT count(*) FROM history_lexical_docs').fetchone()[0] == 0
        assert c.execute('SELECT rowid FROM history_lexical_fts WHERE history_lexical_fts MATCH ?',
                         (history_lexical.expression([['北门']]),)).fetchall() == []


def test_revocation_exclusion_and_foreign_group_apply_after_candidates(tmp_path):
    archive, _, _, tool = setup(tmp_path)
    add(archive, '采购计划')
    add(archive, '采购秘密', group=202)
    assert len(run(tool, query='采购')['results']) == 1
    history = tool._history
    history.excluded = lambda: {history.keyer(101, 'turn', '1')}
    assert run(tool, query='采购')['results'] == []
    history.excluded = lambda: frozenset()
    assert archive.revoke_shared(101, '1') == 'stored'
    assert run(tool, query='采购')['results'] == []
    with sqlite3.connect(history.index.path) as c:
        assert c.execute('SELECT count(*) FROM history_lexical_docs').fetchone()[0] == 0


def test_forward_nodes_indexed_even_when_displayed_body_differs(tmp_path):
    archive, _, _, tool = setup(tmp_path)
    add(archive, segments=[{'type':'forward','data':{'content':[
        {'type':'node','data':{'user_id':44,'nickname':'内部作者','time':NOW-100,'content':'特殊北门'}},
        {'type':'node','data':{'user_id':55,'nickname':'另一作者','time':NOW-90,'content':'特殊南门'}}]}}])
    run(tool)
    details = next(archive.config.root.glob('101/*/*.details'))
    value = json.loads(details.read_text())
    value.update(text='独立的父层正文', complete=True)
    details.write_text(json.dumps(value, ensure_ascii=False)+'\n')
    assert len(run(tool, query='北门', forward_speaker='44')['results']) == 1
    assert run(tool, query='北门', forward_speaker='55')['results'] == []


def test_existing_v2_migration_and_rollback_writes_are_detected(tmp_path, monkeypatch):
    archive, _, _, tool = setup(tmp_path)
    add(archive, '旧采购')
    install = history_lexical.install
    monkeypatch.setattr(history_lexical, 'install', lambda c: False)
    run(tool)
    monkeypatch.setattr(history_lexical, 'install', install)
    assert len(run(tool, query='采购')['results']) == 1
    # An older binary knows only the v2 schema; ordinary triggers invalidate FTS.
    with sqlite3.connect(tool._history.index.path) as c:
        assert c.execute('PRAGMA user_version').fetchone()[0] == 2
        c.execute("UPDATE messages SET name='新称呼' WHERE mid='1'")
    assert len(run(tool, query='新称呼')['results']) == 1
    with closing(tool._history.index.connect_synced()) as c:
        candidate = history_lexical.expression([['新称呼']])
        plan = c.execute('EXPLAIN QUERY PLAN '+history_query.HistoryTools._select()+
                         ' AND '+history_lexical.CANDIDATE_CLAUSE, (candidate,)).fetchall()
        assert any('VIRTUAL TABLE INDEX' in row[3] for row in plan)


def test_bounded_index_catchup_resumes_after_restart(tmp_path):
    archive, _, _, tool = setup(tmp_path)
    for i in range(5):
        add(archive, '采购计划', mid=i+1)
    index = history_query.HistoryIndex(archive.config, 101)
    with closing(index._open()) as c:
        index.sync(c)
        assert history_lexical.refresh(c, select=history_query.HistoryTools._select(),
                                      text=history_query.HistoryTools._text, seconds=0) == 0
        assert not history_lexical.ready(c)
    assert len(run(tool, query='采购')['results']) == 5
    assert tool._history.index.lexical_ready


def test_missing_fts_extension_rolls_back_optional_schema(tmp_path, monkeypatch):
    class WithoutFTS(sqlite3.Connection):
        def execute(self, sql, parameters=()):
            if sql.startswith('CREATE VIRTUAL TABLE'):
                raise sqlite3.OperationalError('no such module: fts5')
            return super().execute(sql, parameters)
    with sqlite3.connect(':memory:', factory=WithoutFTS) as connection:
        assert not history_lexical.install(connection)
        assert connection.execute("SELECT name FROM sqlite_master WHERE name LIKE 'history_lexical_%'").fetchall() == []


def test_readiness_and_results_share_snapshot_with_other_writers(tmp_path):
    archive, _, _, tool = setup(tmp_path)
    add(archive, '采购计划')
    run(tool)
    index = tool._history.index
    with closing(index.connect_synced()) as reader:
        assert reader.in_transaction and index.lexical_ready
        with closing(sqlite3.connect(index.path, timeout=0)) as writer:
            writer.execute("UPDATE messages SET name='另一个进程' WHERE mid='1'")
            with pytest.raises(sqlite3.OperationalError, match='locked'):
                writer.commit()
            writer.rollback()
        assert history_lexical.ready(reader)
