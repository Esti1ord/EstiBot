"""Synthetic shared-resource contracts; no provider or private storage."""
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest

from qq_hermes_bridge.answer_budget import Budget
from qq_hermes_bridge import source_lifetime
from qq_hermes_bridge.native_chat import Turn, parse_turn


def test_atomic_child_reservations_preserve_parent_and_settle():
    budget = Budget(150, tokens=10000, clock=lambda: 0)
    with ThreadPoolExecutor(max_workers=4) as executor:
        tickets = list(executor.map(lambda _: budget.reserve(4096, child=True), range(4)))
    accepted = [t for t in tickets if t]
    assert sum(t.tokens for t in accepted) == 5904
    assert budget.remaining_tokens == 4096
    for ticket in accepted:
        budget.settle(ticket, Turn(True, output_tokens=100))
    assert budget.used == 200 and budget.remaining_tokens == 9800
    assert budget.child_used == 200
    with pytest.raises(ValueError):
        budget.settle(accepted[0])


def test_failed_unknown_attempts_cost_reservations_and_leave_two_parent_calls():
    budget = Budget(150, attempts=4, clock=lambda: 0)
    for _ in range(2):
        ticket = budget.reserve(2048, child=True)
        assert ticket is not None
        budget.settle(ticket, Turn(False, reason='transport_error'))
    assert budget.reserve(64, child=True) is None
    assert budget.used == 4096 and budget.estimated_calls == 2
    for _ in range(2):
        ticket = budget.reserve(2000)
        assert ticket is not None
        budget.settle(ticket)
    assert budget.reserve(64) is None


def test_deadline_tools_and_known_zero_usage():
    clock = [0]
    budget = Budget(60, tools=2, clock=lambda: clock[0])
    assert budget.child_deadline() == 35
    ticket = budget.reserve(1000)
    turn = parse_turn({'choices': [{'message': {'content': 'ok'}}],
                      'usage': {'completion_tokens': 0, 'prompt_tokens': 100, 'prompt_cache_hit_tokens': 60}})
    assert budget.settle(ticket, turn) == 0
    missing = parse_turn({'choices': [{'message': {'content': 'ok'}}]})
    assert budget.settle(budget.reserve(500), missing) == 500
    assert budget.prompt_tokens == 100 and budget.cached_tokens == 60
    assert budget.take_tool() and budget.take_tool() and not budget.take_tool()
    clock[0] = 35
    assert budget.child_deadline() is None and budget.reserve(64, child=True) is None
    clock[0] = 60
    assert budget.reserve(64) is None


def test_mutation_leases_cover_inflight_failure_and_separate_databases(tmp_path):
    first = SimpleNamespace(database_path=tmp_path/'a.sqlite3')
    second = SimpleNamespace(database_path=tmp_path/'b.sqlite3')
    a = source_lifetime.watch(first.database_path)
    b = source_lifetime.watch(second.database_path)
    inside = []
    @source_lifetime.invalidates
    def remove(owner):
        inside.append(source_lifetime.watch(owner.database_path))
        assert not a() and not inside[-1]()
        raise RuntimeError('fixture')
    with pytest.raises(RuntimeError):
        remove(first)
    assert not a() and not inside[0]() and b()
    assert source_lifetime.watch(first.database_path)()


def test_append_only_file_watch_rejects_delete_replace_and_rewrite(tmp_path):
    path=tmp_path/'source.jsonl';path.write_text('original\n')
    lease=source_lifetime.file_watch(path)
    with path.open('a') as stream:stream.write('next\n')
    assert lease()
    path.unlink();assert not lease()
    path.write_text('another source\n');assert not lease()
    lease=source_lifetime.file_watch(path)
    path.write_text('rewritten bytes')
    assert not lease()
