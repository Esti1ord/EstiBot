"""Bounded, transient feedback observations; never a participation/learning input."""
from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass, field
import math
import threading

from .speech_intent import STANCES

MAX_RECORDS = 200
FEEDBACK_WINDOW_SECONDS = 300
RETENTION_SECONDS = 86400
THUMBS_UP_IDS = frozenset({'76', '128077'})
SHORT_FEEDBACK = {
    '说得对': 'positive', '有道理': 'positive', '谢谢': 'positive',
    '答非所问': 'negative', '不对': 'negative', '没懂': 'unclear',
}


def short_feedback(text: str) -> str:
    if type(text) is not str or len(text) > 40:
        return ''
    return SHORT_FEEDBACK.get(text.strip().strip('。！!？?.,， '), '')


@dataclass(repr=False)
class _Record:
    group_hash: str
    reply_key: str
    timestamp: float
    stance: str
    spontaneous: bool
    feedback: Counter = field(default_factory=Counter)
    emojis: dict[str, int] = field(default_factory=dict)
    immediate_pending: bool = True

    def reactions(self) -> dict[str, int]:
        return {'like': sum(n for key, n in self.emojis.items() if key in THUMBS_UP_IDS),
                'other': sum(n for key, n in self.emojis.items() if key not in THUMBS_UP_IDS)}


class Probe:
    """Metadata only, at most 200 sent records / 24 hours across all groups.

    Keys are caller-minted opaque hashes. No text, nickname, account identifier,
    prompt or point is retained. Counts are observations, never approval scores.
    """
    def __init__(self):
        self._records = deque(maxlen=MAX_RECORDS)
        self._notices = deque(maxlen=MAX_RECORDS)
        self._lock = threading.RLock()

    def _expire(self, now: float) -> None:
        self._records = deque((r for r in self._records if 0 <= now - r.timestamp <= RETENTION_SECONDS), maxlen=MAX_RECORDS)

    def clear(self, group_hash: str) -> None:
        with self._lock:
            self._notices = deque((item for item in self._notices if item[0] != group_hash), maxlen=MAX_RECORDS)
            self._records = deque((r for r in self._records if r.group_hash != group_hash), maxlen=MAX_RECORDS)

    def sent(self, group_hash: str, reply_key: str, *, now: float, stance: str, spontaneous: bool) -> None:
        with self._lock:
            if not group_hash or not reply_key or not math.isfinite(now):
                return
            self._expire(now)
            if any(r.group_hash == group_hash and r.reply_key == reply_key for r in self._records):
                return
            for row in self._records:
                if row.group_hash == group_hash:
                    row.immediate_pending = False
            self._records.append(_Record(group_hash, reply_key, now, stance if stance in STANCES else 'unknown', spontaneous is True))

    def reaction(self, group_hash: str, reply_key: str, counts: tuple[tuple[str, int], ...], *, now: float) -> bool:
        with self._lock:
            self._expire(now)
            row = next((r for r in self._records if r.group_hash == group_hash and r.reply_key == reply_key), None)
            self._notices.append((group_hash, now, row is not None))
            if row is None:
                return False
            # NapCat counts are reported totals, not increments. Repeated snapshots
            # replace counts; zero removes a reaction rather than adding a vote.
            for emoji, count in counts:
                if emoji in row.emojis or len(row.emojis) < 32:
                    if count:
                        row.emojis[emoji] = count
                    else:
                        row.emojis.pop(emoji, None)
            return True

    def inbound(self, group_hash: str, text: str, *, reply_key: str = '', now: float) -> str:
        with self._lock:
            self._expire(now)
            rows = [r for r in self._records if r.group_hash == group_hash]
            row = (next((r for r in reversed(rows) if r.reply_key == reply_key), None) if reply_key else
                   next((r for r in reversed(rows) if r.immediate_pending), None))
            # Unquoted short words bind only to the first following group message.
            for record in rows:
                record.immediate_pending = False
            kind = short_feedback(text)
            if row is None or not kind or now - row.timestamp > FEEDBACK_WINDOW_SECONDS:
                return ''
            row.feedback[kind] += 1
            return kind

    def review(self, group_hash: str, *, now: float, limit: int = 20) -> dict:
        with self._lock:
            # Read-only even for expiry; producers prune retained records.
            rows = [r for r in self._records if r.group_hash == group_hash and 0 <= now - r.timestamp <= RETENTION_SECONDS]
            notices = [item for item in self._notices if item[0] == group_hash and 0 <= now - item[1] <= RETENTION_SECONDS]
            samples = [r for r in rows if r.spontaneous][-max(1, min(200, limit)):]
            reactions = Counter({"like": 0, "other": 0})
            for row in rows:
                reactions.update(row.reactions())
            return {'content_hidden': True, 'retention_seconds': RETENTION_SECONDS,
                    'reaction_status': 'observed' if any(item[2] for item in notices) else 'unmatched' if notices else 'no_events',
                    'recent_notice_count': len(notices), 'matched_notice_count': sum(item[2] for item in notices),
                    'tracked_replies': len(rows), 'spontaneous_count': sum(r.spontaneous for r in rows),
                    'stance_counts': dict(Counter(r.stance for r in samples)),
                    'reaction_counts': dict(reactions),
                    'samples': [{'group_hash': row.group_hash, 'timestamp': row.timestamp,
                        'stance': row.stance, 'feedback_counts': dict(row.feedback),
                        'reaction_counts': row.reactions()} for row in reversed(samples)]}
