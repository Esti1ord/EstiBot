"""Local, disposable bigram candidates; original history remains authoritative.

FTS stores encoded character pairs, not generated summaries or embeddings. Every
candidate still passes the original literal predicates and eligibility checks.
"""
from __future__ import annotations

import json
import sqlite3
import time


def _grams(text: str) -> set[str]:
    text = text.casefold()
    return {f'g{ord(a):x}x{ord(b):x}' for a, b in zip(text, text[1:])}


def expression(branches: list[list[str]]) -> str | None:
    """A necessary (not sufficient) condition for every OR branch.

    A branch without a positive two-character term cannot safely be narrowed.
    A bounded subset of pairs keeps long queries cheap without losing matches.
    """
    alternatives = []
    for branch in branches:
        positives = [term for term in branch if not term.startswith('-') and len(term) >= 2]
        if not positives:
            return None
        term = max(positives, key=len)
        grams = sorted(_grams(term))
        alternatives.append('(' + ' AND '.join(grams[:8]) + ')')
    return ' OR '.join(alternatives) if alternatives else None


def install(connection: sqlite3.Connection) -> bool:
    """Additive schema: old code can still read user_version=2 after rollback."""
    # Contentless deletion is available in SQLite >=3.43. Older installations
    # retain the exact scan; don't create a partially usable acceleration schema.
    if sqlite3.sqlite_version_info < (3, 43, 0):
        return False
    if connection.execute("SELECT 1 FROM sqlite_master WHERE name='history_lexical_fts'").fetchone():
        return True
    connection.execute('SAVEPOINT lexical_install')
    try:
        connection.execute("CREATE VIRTUAL TABLE history_lexical_fts USING fts5("
                           "tokens,content='',contentless_delete=1,detail=none)")
        connection.execute('CREATE TABLE history_lexical_docs ('
                           'id INTEGER PRIMARY KEY, fingerprint TEXT UNIQUE NOT NULL)')
        connection.execute('CREATE TABLE history_lexical_dirty (fingerprint TEXT PRIMARY KEY)')
        # Ordinary-table triggers only: trusted_schema remains OFF. The source
        # owner and an older bridge binary both invalidate this derived index.
        for table, field in (('messages', 'fingerprint'), ('extras', 'parent')):
            for event, aliases in (('INSERT', ('new',)), ('DELETE', ('old',)), ('UPDATE', ('old', 'new'))):
                statements = ''.join('INSERT INTO history_lexical_dirty '
                                     f'SELECT {alias}.{field} WHERE NOT EXISTS '
                                     '(SELECT 1 FROM history_lexical_dirty '
                                     f'WHERE fingerprint={alias}.{field});' for alias in aliases)
                connection.execute(f'CREATE TRIGGER history_lexical_{table}_{event.lower()} '
                                   f'AFTER {event} ON {table} BEGIN {statements} END')
        for event, alias in (('INSERT', 'new'), ('DELETE', 'old')):
            connection.execute(f'CREATE TRIGGER history_lexical_revoked_{event.lower()} '
                               f'AFTER {event} ON revoked BEGIN '
                               'INSERT INTO history_lexical_dirty '
                               f'SELECT fingerprint FROM messages WHERE mid={alias}.mid '
                               'AND NOT EXISTS (SELECT 1 FROM history_lexical_dirty q '
                               'WHERE q.fingerprint=messages.fingerprint); END')
        connection.execute('INSERT INTO history_lexical_dirty SELECT fingerprint FROM messages')
        connection.execute('RELEASE lexical_install')
        return True
    except sqlite3.OperationalError as error:
        connection.execute('ROLLBACK TO lexical_install')
        connection.execute('RELEASE lexical_install')
        if 'no such module: fts5' in str(error):
            return False
        raise


def refresh(connection, *, select, text, seconds=0.5):
    """Bound each foreground/background catch-up; pending work means scan fallback."""
    deadline = time.monotonic() + seconds
    processed = 0
    while time.monotonic() < deadline:
        pending = connection.execute('SELECT fingerprint FROM history_lexical_dirty LIMIT 64').fetchall()
        if not pending:
            break
        for item in pending:
            fingerprint = item[0]
            old = connection.execute('SELECT id FROM history_lexical_docs WHERE fingerprint=?',
                                     (fingerprint,)).fetchone()
            if old:
                connection.execute('DELETE FROM history_lexical_fts WHERE rowid=?', (old[0],))
                connection.execute('DELETE FROM history_lexical_docs WHERE id=?', (old[0],))
            row = connection.execute(select + ' AND m.fingerprint=?', (fingerprint,)).fetchone()
            if row is not None:
                grams = _grams(row['name'] + ' ' + text(row))
                # Forward-author searches inspect the node's own text even when
                # a different complete supplement is the displayed parent body.
                details = json.loads(row['details']) if row['details'] else {}
                for node in details.get('nodes', []):
                    grams.update(_grams(node['text']))
                ident = connection.execute('INSERT INTO history_lexical_docs(fingerprint) VALUES (?)',
                                           (fingerprint,)).lastrowid
                connection.execute('INSERT INTO history_lexical_fts(rowid,tokens) VALUES (?,?)',
                                   (ident, ' '.join(sorted(grams))))
            connection.execute('DELETE FROM history_lexical_dirty WHERE fingerprint=?', (fingerprint,))
            processed += 1
            if time.monotonic() >= deadline:
                break
    connection.commit()
    return processed


def ready(connection) -> bool:
    return connection.execute('SELECT 1 FROM history_lexical_dirty LIMIT 1').fetchone() is None


CANDIDATE_CLAUSE = (
    'm.fingerprint IN (SELECT d.fingerprint FROM history_lexical_fts f '
    'JOIN history_lexical_docs d ON d.id=f.rowid WHERE history_lexical_fts MATCH ?)'
)
