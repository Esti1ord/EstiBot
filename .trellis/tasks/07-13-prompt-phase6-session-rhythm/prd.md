# Phase 6: Ephemeral Session Rhythm

## Objective

Add a bounded in-memory per-group session-rhythm layer so direct and proactive
replies match how the group is speaking now, while storing no durable conversation
or personal data and preserving explicit user/group preferences inside current
social-risk constraints.

## Typed rhythm contract

Represent at least:

- tempo: quiet, steady, or rapid;
- active participation: solo, small, or crowded;
- current message length: short, normal, or long;
- expressiveness: sparse, normal, or high punctuation/emoji intensity;
- topic heat: cool, warm, or hot;
- emotional temperature: cool, warm, or heated;
- serious/sensitive clamp;
- freshness/expiry and fixed confidence band.

## Requirements

1. Add a pure deterministic `session_rhythm` module with immutable typed
   observations/state/style card and no runtime/storage/provider/model/network/
   OneBot/QQ/Hermes imports.
2. Add a bounded per-group in-memory tracker with injected monotonic clock,
   maximum groups/observations, TTL, topic-switch reset, invalid/decreasing-clock
   fail-closed behavior, copy/pickle/repr safety, and no persistence.
3. Runtime supplies only bounded aggregate signals: timestamp/delta, active
   speaker count, message length band, punctuation/emoji intensity, topic hash or
   bounded non-diagnostic label, emotional temperature, bot participation, and
   sensitive/hostile flags. Do not store raw messages, names, IDs, nicknames,
   preferences, or replies in tracker state.
4. Session rhythm temporarily adjusts style within hard bounds:
   - rapid light banter may shorten replies and allow mild playfulness;
   - quiet/technical turns may allow one short explanation;
   - serious/heated/sensitive context suppresses teasing and emoji;
   - current ReplyBrief fact/detail/risk and explicit current request remain
     authoritative; rhythm cannot reduce factuality or override privacy/safety.
5. Compile one short positive `session_style` card in the social_v2
   `conversation_state` layer. It is independent from group/user cards and never
   exposes counts/timestamps/topics or says that behavior was learned.
6. Direct and proactive use the same tracker/resolver. Proactive consumes active
   speaker count, topic saturation/heat, tempo, recent bot participation, and
   social risk when deciding/formatting insertion; it must not become more eager
   merely because the chat is active.
7. Topic switch and TTL expire old rhythm. Overnight/restart starts neutral; no
   state is written to context cache, SQLite, logs, or group files.
8. Add `SESSION_RHYTHM_ENABLED=true` with per-group disable/override and an exact
   off rollback that yields the Phase-5 prompt byte-for-byte.
9. Diagnostics/admin/metrics expose only enabled, fixed bands, group-state count,
   observation count buckets, expired/reset counters, and booleans; no group IDs,
   topic hash/label, timestamps, raw deltas, content, or cards.
10. No additional model call is allowed.

## Tests and gates

- Pure signal/state/tracker bounds, invalid types/clock, TTL, topic switch,
  capacity eviction, group isolation, restart neutrality, copy/pickle/repr.
- Rapid joke chain, quiet technical exchange, serious/heated argument, high emoji,
  long explanation, topic switch, overnight expiry, and recent bot participation.
- Exact precedence/current-risk clamps: serious suppresses teasing even if group/
  user tolerates it; rhythm cannot shorten required factual explanation into an
  unsafe fragment; current explicit length request remains authoritative when safe.
- Direct/proactive shared tracker, no increased proactive insertion, pre-model
  silence unchanged, and no user card in proactive.
- Disabled mode prompt byte-identical to Phase 5; enabled cards bounded and
  content-free; no state persists to context/SQLite/group files.
- Invented session replay improves situational tone/length fit and preserves group/
  user/new-user fixtures.
- Naturalness, group/user style replays, strict search evaluator, prompt-size/
  branch gates, full suite, compile/shell/diff/static privacy pass.

## Rollback

Disable globally or per group. Existing group/user profiles remain unchanged and
social_v2 immediately returns to the Phase-5 resolved cards.

## Non-goals

- Do not add outcome feedback learning (Phase 8).
- Do not add naturalness retry/repair (Phase 7).
- Do not persist session state.

