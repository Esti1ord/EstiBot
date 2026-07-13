# Phase 8: Bounded Feedback Learning

## Objective

Adapt group/user style confidence from high-confidence interaction outcomes while
keeping ambiguous engagement weak, preventing bot-origin echo loops, updating
asynchronously, and preserving fully reversible group/user/session behavior.

## Feedback contracts

Fixed high-confidence positive signals:

- explicit approval of Esti's response/style;
- positive direct continuation or positive quote/reply to Esti on the same topic;
- administrator reinforcement.

Fixed high-confidence negative signals:

- explicit correction of Esti's response/style;
- explicit rejection of nickname/teasing/detail/directness/emoji/code switching;
- administrator disable;
- message deletion/retraction when a canonical event is available;
- repeated naturalness repair associated with the same applied style feature.

Ambiguous weak signals only:

- laughter, immediate follow-up, silence, topic change, generic acknowledgment,
  or continued group activity. None can establish/reject a feature alone.

## Requirements

1. Add pure immutable feedback signal, applied-style trace, pending interaction,
   aggregate update, and result contracts. Repr/errors/diagnostics contain fixed
   enums/counts only.
2. At prompt/send time create a bounded internal `StyleApplicationTrace` containing
   only exact applied group feature names/enum values, user preference names/enum
   values, session bands, guard reason/action, route, and group-scoped HMAC user
   key. It contains no messages, nickname value, IDs, prompt, reply, topic, URL,
   evidence, or provider/model identity.
3. Maintain a bounded in-memory pending-feedback tracker with TTL/capacity,
   per-group/user isolation, injected monotonic clock, restart neutrality, and no
   durable chat/reply content.
4. Classify feedback deterministically from canonical direct/reply/delete/admin/
   guard events. Only feedback clearly tied to a pending Esti interaction may
   update style confidence.
5. Persist aggregate feedback counts/weights and per-feature repair streaks in the
   existing per-group SQLite schema v3. No raw messages/replies/nicknames/IDs/
   topics are stored in feedback tables.
6. Positive/negative updates are bounded and cannot immediately override minimum
   samples, distinct speakers, explicit disable, current explicit request, social
   risk, or hard invariants. Negative explicit rejection disables or sharply
   decays the exact user preference as applicable; admin controls remain highest.
7. Ambiguous signals may adjust aggregate confidence only weakly after repeated
   independent observations and never alone qualify a group/user feature.
8. Prevent echo chambers:
   - bot outputs are never style samples;
   - approved tokens recently emitted by Esti are marked bot-origin in a bounded
     ephemeral ledger;
   - human repetition of those tokens is held as echo adoption and cannot become a
     group signal until independently used by multiple distinct human speakers
     after the bot-origin window;
   - no bot output or raw phrase is persisted.
9. Naturalness repair is negative only after repeated repairs for the same applied
   feature; a single repair does not erase a preference. Successful first-pass
   output is not automatically positive feedback.
10. All feedback persistence runs asynchronously with bounded pending tasks,
    per-operation timeout, per-group serialization, and fixed failure counters.
    Failure never blocks reply sending or prompt generation.
11. Add independent `FEEDBACK_LEARNING_MODE=disabled|observe|apply`, default
    `observe`. Observe records aggregate diagnostics but does not change
    qualification/weights. Apply updates profiles. Per-group overrides and exact
    off rollback are required.
12. Admin/metrics/logs expose fixed signal/result/mode enums, counts, streak buckets,
    pending/expired/drop counts, and booleans only. No content, keys, preference
    values, cards, database paths, or exact timestamps.

## Tests and gates

- Pure classification matrices for every positive/negative/ambiguous signal,
  false positives, third-party/unrelated events, hostile values, and tie/TTL.
- Pending tracker bounds, clock failures, isolation, expiry, restart, copy/pickle,
  no content retention.
- SQLite v2→v3 exact transactional migration, aggregation/weight bounds,
  idempotence, concurrent updates, corruption/path safety, reset/disable/admin.
- Explicit nickname/style rejection, positive continuation, admin reinforce/disable,
  deletion, repeated repair threshold, ambiguous non-qualification.
- Bot-origin ledger/echo adoption: bot excluded, one human insufficient, multiple
  independent humans after the window qualify; cross-group/users isolated.
- Observe mode changes no card/profile/prompt; apply mode updates only intended
  feature; disabled exact Phase-7 behavior.
- Async failure/nonblocking send, bounded task/shutdown, passive privacy.
- Invented feedback replay proves recovery from an injected bad preference and
  retention/reinforcement of a good one without engagement-only gaming.
- All naturalness/group/user/session/guard replays, strict search evaluator, full
  suite, compile/shell/diff/static privacy pass.

## Rollback

Set observe/disabled globally or per group. Existing profiles remain readable and
prompt behavior immediately returns to Phase 7 resolution.

## Non-goals

- Do not add Phase 9 detailed admin UI beyond safe operational controls.
- Do not use an LLM sentiment/judge.
- Do not treat raw engagement as success.

## Verification status (2026-07-13)

- [x] Immutable feedback/trace/tracker contracts, deterministic classification,
  bounded echo prevention, and content-safe repr/copy/pickle behavior verified.
- [x] SQLite v2-to-v3 exact migration, idempotence, bounded aggregate updates,
  observe/apply behavior, rejection/admin precedence, repair threshold, reset, and
  no-content storage verified.
- [x] Direct/proactive successful-send registration, naturalness repair after send,
  OneBot reply/delete wiring, disabled prompt byte identity, async cap/timeout/
  shutdown, and runtime passive privacy verified.
- [x] Feedback replay passed 4/4 with score 1.0; strict search evaluator passed all
  64 categories/dimensions at 1.0; naturalness guard passed with 1.0 normal
  acceptance, 1.0 failure detection, and 0.0 neutral repair rate.
- [x] Full test suite passed (`1398 passed`), Python compilation passed, shell
  syntax passed, `git diff --check` passed, and feedback static privacy/import
  audits passed.
