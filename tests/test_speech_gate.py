"""Invented events verify deterministic gates; no runtime/provider/QQ calls."""
from dataclasses import asdict
import json
import os
import random
import subprocess
import sys

import pytest

from qq_hermes_bridge import speech_gate as gate


def event(**changes):
    return {"message_id": 987654321, "time": 1800000000, **changes}


def opportunity(group=101, source=None, *, default=.2, overrides=None):
    return gate.opportunity_gate(group, event() if source is None else source,
        engage_by_group={} if overrides is None else overrides, default_p=default)


def sending(group=101, source=None, *, default=.5, overrides=None, obligation=False):
    return gate.send_gate(group, event() if source is None else source,
        send_by_group={} if overrides is None else overrides,
        default_p=default, obligation=obligation)


@pytest.mark.parametrize("call", [opportunity, sending])
@pytest.mark.parametrize("probability,expected", [(0, False), (1, True)])
def test_probability_endpoints_are_exact(call, probability, expected):
    result = call(default=probability)
    assert result.enter is expected and result.p == probability
    assert len(result.seed) == 64 and set(result.seed) <= set("0123456789abcdef")


@pytest.mark.parametrize("call", [opportunity, sending])
def test_group_override_and_unlisted_group_default(call):
    assert call(overrides={101: 1, 202: 0}).enter
    assert not call(202, overrides={101: 1, 202: 0}).enter
    assert call(303, default=.3, overrides={101: 1}).p == .3


@pytest.mark.parametrize("call,frozen", [(opportunity, .2), (sending, .5)])
@pytest.mark.parametrize("invalid", [None, True, "0.7", float("nan"), float("inf"), -.1, 1.1, pytest.param(10 ** 1000, id="huge_integer")])
def test_invalid_probabilities_use_default_not_clamping_or_new_draw(call, frozen, invalid):
    assert call(default=.4, overrides={101: invalid}) == call(default=.4)
    assert call(default=invalid).p == frozen
    assert call(default=invalid, overrides={101: .7}).p == .7


def test_same_input_reproduces_and_event_content_cannot_change_draw():
    first = opportunity()
    assert first == opportunity(source=event(message=[{"type": "text", "data": {"text": "private sentinel"}}],
        raw_message="another secret", user_id=888888888, sender={"nickname": "private name"}))
    assert first.seed == opportunity(default=.9).seed
    assert first == opportunity(source=event(message_id="987654321"))
    assert "private" not in repr(first) and "987654321" not in repr(first)
    assert set(asdict(first)) == {"enter", "p", "seed", "kind"}


def test_seed_changes_by_group_message_time_bucket_and_gate_kind():
    first = opportunity()
    assert first.kind == "opportunity" and sending().kind == "send"
    assert first.seed != opportunity(202).seed
    assert first.seed != opportunity(source=event(message_id=987654322)).seed
    assert first.seed == opportunity(source=event(time=1800000059)).seed
    assert first.seed != opportunity(source=event(time=1800000060)).seed
    assert first.seed != sending().seed


def test_missing_timestamp_is_stable_and_never_uses_wall_clock():
    first = opportunity(source={"message_id": 12})
    assert first == opportunity(source={"message_id": "12"})
    assert first == opportunity(source={"message_id": 12, "time": 0})
    assert first.seed != opportunity(source={"message_id": 13}).seed


@pytest.mark.parametrize("source", [{}, {"message_id": None}, {"message_id": True},
    {"message_id": "private non-id"}, {"message_id": "1" * 81},
    event(time=True), event(time="private time"), event(time=-1),
    event(time=float("nan")), event(time=float("inf"))])
def test_invalid_event_metadata_has_fixed_content_free_error(source):
    with pytest.raises(ValueError, match="^speech_gate_event$"):
        opportunity(source=source)


@pytest.mark.parametrize("group", [None, True, 0, -1, "101"])
def test_invalid_group_has_fixed_error(group):
    with pytest.raises(ValueError, match="^speech_gate_group$"):
        opportunity(group)


def test_signed_platform_message_ids_are_supported():
    assert opportunity(source=event(message_id=-12)) == opportunity(source=event(message_id="-12"))


def test_real_at_send_obligation_does_not_read_metadata_or_draw(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("obligation must bypass the lottery")
    monkeypatch.setattr(gate, "_draw", forbidden)
    result = sending(source={}, default=0, overrides={101: 0}, obligation=True)
    assert asdict(result) == {"enter": True, "p": 1.0, "seed": "", "kind": "send"}


def test_global_random_state_is_not_consumed(monkeypatch):
    before = random.getstate()
    monkeypatch.setattr(random, "random", lambda: pytest.fail("no global random"))
    opportunity()
    sending()
    assert random.getstate() == before


def test_digest_is_stable_across_python_hash_seeds():
    code = ('import json; from dataclasses import asdict; '
        'from qq_hermes_bridge.speech_gate import opportunity_gate; '
        'print(json.dumps(asdict(opportunity_gate(101, '
        '{"message_id":987654321,"time":1800000000},engage_by_group={},default_p=.2))))')
    values = [subprocess.check_output([sys.executable, "-c", code],
        env={**os.environ, "PYTHONHASHSEED": seed}, text=True) for seed in ("1", "987")]
    assert values[0] == values[1]
    assert json.loads(values[0]) == asdict(opportunity())


def test_frozen_probabilities_have_separate_draws_on_invented_event_population():
    # Fixed deterministic population sanity check, not live frequency evidence.
    engage = send = both = 0
    for number in range(1, 5001):
        source = event(message_id=number)
        a, b = opportunity(source=source), sending(source=source)
        engage += a.enter
        send += b.enter
        both += a.enter and b.enter
    assert 850 < engage < 1150
    assert 2250 < send < 2750
    assert 375 < both < 625


def test_version_one_draws_are_pinned_for_audit_reproducibility():
    assert opportunity().seed == "eb8865c35d57f7ce4237524fd52d189aa1844f205b386972ca8e153c41d6bbbc"
    assert sending().seed == "3cb0e54c91fc90d055a109140e9844ea09920c6815967fd1978f64bc36d8c051"
