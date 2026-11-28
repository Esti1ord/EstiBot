"""No-provider admission tests, including concurrent leases and recovery epochs."""
from concurrent.futures import ThreadPoolExecutor

import pytest

from qq_hermes_bridge.model_congestion import Gate, congested


def gate():
    now = [100.]
    return Gate(enabled=True, clock=lambda: now[0]), now


def open_cooldown(g):
    for _ in range(2):
        lease, reason = g.acquire()
        assert not reason
        g.finish(lease, failed=True)


def test_two_failures_skip_then_only_one_real_request_probes():
    g, now = gate()
    open_cooldown(g)
    assert g.acquire() == (None, 'cooldown')
    now[0] += 30
    probe, _ = g.acquire()
    assert probe.probe
    assert g.acquire() == (None, 'recovery_probe')
    g.finish(probe, failed=False)
    lease, reason = g.acquire()
    assert lease and not reason and not lease.probe
    g.finish(lease, failed=False)
    assert g.status()['active'] == 0


def test_success_breaks_failure_sequence_and_failed_probe_reopens():
    g, now = gate()
    for failed in (True, False, True):
        lease, _ = g.acquire(); g.finish(lease, failed=failed)
    assert g.status()['cooldown_remaining_seconds'] == 0
    lease, _ = g.acquire(); g.finish(lease, failed=True)
    now[0] += 30
    probe, _ = g.acquire(); g.finish(probe, failed=True)
    assert g.status()['cooldown_remaining_seconds'] == 30


def test_late_success_cannot_clear_new_cooldown():
    g, _ = gate()
    late, _ = g.acquire()
    open_cooldown(g)
    g.finish(late, failed=False)
    assert g.acquire() == (None, 'cooldown')
    assert g.status()['active'] == 0


def test_cancellation_releases_slot_and_does_not_claim_recovery():
    g, now = gate()
    lease, _ = g.acquire(); g.finish(lease, failed=None)
    assert g.status()['consecutive_failures'] == 0
    open_cooldown(g);now[0] += 30
    probe, _ = g.acquire();g.finish(probe, failed=None)
    next_probe, reason = g.acquire()
    assert next_probe.probe and not reason
    g.finish(next_probe, failed=False)


def test_thread_safe_no_waiting_slots():
    g, _ = gate()
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: g.acquire(), range(8)))
    leases = [lease for lease, _ in results if lease]
    assert len(leases) == 2
    assert sum(reason == 'inflight' for _, reason in results) == 6
    for lease in leases:g.finish(lease, failed=False)
    assert g.status()['active'] == 0


@pytest.mark.parametrize('reason,status,expected', [('timeout', None, True), ('network_error',None,True),
    ('http_status',503,True),('http_status',408,True),('http_status',401,False),('http_status',429,False),
    ('http_status','503',False),('empty_answer',None,False)])
def test_only_observed_transient_failures_count(reason,status,expected):
    assert congested(reason,status) is expected


def test_configuration_default_off_and_explicit_enable(monkeypatch):
    from qq_hermes_bridge.model_routing import load_model_routing_config
    monkeypatch.delenv('PRIMARY_CHAT_CONGESTION_ENABLED', raising=False)
    monkeypatch.delenv('PRIMARY_CHAT_CONGESTION_MAX_INFLIGHT', raising=False)
    cfg = load_model_routing_config()
    assert not cfg.primary_chat_congestion_enabled and cfg.primary_chat_congestion_max_inflight == 2
    monkeypatch.setenv('PRIMARY_CHAT_CONGESTION_ENABLED', 'true')
    monkeypatch.setenv('PRIMARY_CHAT_CONGESTION_MAX_INFLIGHT', '6')
    cfg = load_model_routing_config()
    assert cfg.primary_chat_congestion_enabled and cfg.primary_chat_congestion_max_inflight == 6


def test_expired_cooldown_clears_timestamp_and_waits_for_older_inflight_before_probing():
    now = [0.0]
    g = Gate(enabled=True, max_inflight=2, clock=lambda: now[0])
    older, _ = g.acquire()
    fail1, _ = g.acquire()
    g.finish(fail1, failed=True)
    fail2, _ = g.acquire()
    g.finish(fail2, failed=True)
    now[0] += 30.0
    # Older pre-cooldown lease still active: single-flight recovery waits for it to finish.
    assert g.acquire() == (None, 'recovery_probe')
    g.finish(older, failed=False)
    probe, reason = g.acquire()
    assert probe is not None and probe.probe and not reason
    g.finish(probe, failed=False)
    normal, reason = g.acquire()
    assert normal is not None and not normal.probe and not reason
    g.finish(normal, failed=False)
