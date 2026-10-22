from datetime import datetime, timezone, timedelta

import pytest
from qq_hermes_bridge import prompt_time, proactive


@pytest.mark.parametrize('instant,today,yesterday', [
    (datetime(2026, 10, 21, 15, 59, tzinfo=timezone.utc), '2026-10-21', '2026-10-20'),
    (datetime(2026, 10, 21, 16, 0, tzinfo=timezone.utc), '2026-10-22', '2026-10-21'),
    (datetime(2026, 10, 22, 0, 0, tzinfo=timezone.utc), '2026-10-22', '2026-10-21'),
    (datetime(2026, 10, 21, 12, 0, tzinfo=timezone(timedelta(hours=-7))), '2026-10-22', '2026-10-21'),
    (datetime(2026, 10, 22, 0, 0), '2026-10-22', '2026-10-21'),
])
def test_relative_date_uses_chat_clock(instant, today, yesterday):
    value = prompt_time.current_date_context(instant)
    assert f'今天={today}' in value and f'昨天={yesterday}' in value
    assert '+0800' in value
    if instant.tzinfo:
        assert prompt_time.message_time_label(instant.timestamp()).startswith(today)


@pytest.mark.parametrize('hour,minute,expected', [(16, 29, False), (16, 30, True), (23, 59, True), (0, 29, True), (0, 30, False)])
def test_night_window_is_beijing_even_on_utc_hosts(hour, minute, expected):
    ts = datetime(2026, 10, 22, hour, minute, tzinfo=timezone.utc).timestamp()
    assert proactive.is_night_time(ts, night_start='00:30', night_end='08:30') == expected


def test_default_clock_requests_chat_timezone(monkeypatch):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            assert tz is prompt_time.CHAT_TIMEZONE
            return datetime(2026, 10, 22, 0, 0, tzinfo=tz)
    monkeypatch.setattr(prompt_time, 'datetime', Clock)
    assert '今天=2026-10-22' in prompt_time.current_date_context()
