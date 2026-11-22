# Background atmosphere observation

## 1. Scope / trigger

`atmosphere_observer.py` observes new admitted human group messages after
`runtime.remember_message` stores them. All groups share the feature. It is
default-off, observation-only and has no reply enqueue/send callback. The
operator authorized background deployment and later allowed Agent review to
conditionally enable sending. The first content review failed; actual sending
remains unimplemented and disabled.

## 2. Signatures

`Settings.from_env()`, `Settings.threshold_for(group)`,
`Settings.model_config(base_url, api_key_env)`;
`context_rows(items, *, bot_id, limit, accounts)`;
`Observer.notify(group, event)`, `invalidate(group)`, `close()`, `status(group)`.
Runtime adapters: `atmosphere_snapshot`, `atmosphere_lease`, `atmosphere_runtime`.

## 3. Contracts

The `ATMOSPHERE_` env settings are `OBSERVER_ENABLED`, `MODEL`, `BASE_URL`,
`API_KEY_ENV`, `THRESHOLD`, `THRESHOLDS_BY_GROUP` (JSON), `INTERVAL_SECONDS`,
`TIMEOUT_SECONDS`, `CONTEXT_MESSAGES`, `CONCURRENCY`. Defaults and rationale are
in `docs/research/2026-11-22-background-atmosphere-observer.md`. Restart applies
settings. Invalid operator numeric settings raise an explicit configuration
error rather than silently changing their meaning.

One worker and revision counter per group coalesce arrivals. Capture context
after the global slot wait; defer while direct replies are pending/in flight.
No new human messages means no further model call. Reads use the existing raw
context including own successful messages, available OCR, quote previews and
platform mentions. Exclude pending drafts and currently blocked senders.

One native JSON request, no tools, no retries or paid fallback; 1024 output tokens
and the configured request deadline. Output fields: `note`, integer `urge` in
0..100, `anchor`, `point`. Nonempty points require an anchor from that window.
The threshold is not in the prompt: compare the positive urge and nonempty
point/anchor locally. This is an ordinal preference, not calibrated probability.

The short note is in-memory, revisable, group-local and not ordinary reply or
memory input. Expire it after ten quiet minutes and on changed source/moderation
lease. Recall invalidates/cancels its group and uses existing trace deletion.
Shutdown cancels workers. Revoked in-flight work cannot restore a note or trace.

Reuse the private `atmosphere_observation` reply-trace stage for context,
previous note, result, threshold, duration, anchor age and arrivals during the
call. Existing redaction, rotation and deletion own those records. Passive admin
returns only settings/counters. Billing purpose `atmosphere_observer` is separate
from last-success chat/vision/image selection and request-fallback statistics.

## 4. Validation / error matrix

| Case | Result |
| --- | --- |
| Burst while worker sleeps | One latest snapshot |
| Arrivals during model call | One subsequent updated observation |
| Direct reply busy / global slot occupied | Wait; capture latest context later |
| Empty, invalid, truncated or timed-out output | One failure record; no immediate retry or QQ notice |
| Source recall / group removal / block change during call | Discard result and note |
| Silent result / below threshold | Record observation, no candidate |
| At or above threshold | Record candidate only; no outgoing message |
| Bot-only message or pending draft | No observer wake-up |

## 5. Good / base / bad cases

Good: retain an original quote and its author, update a short note, and compare
the same desire score at several thresholds offline. Base: disabled setting has
no background calls. Bad: dispatching a QQ reply from this observer, treating
its note as factual memory, or pushing one job per incoming message.

## 6. Tests

`test_atmosphere_observer.py` covers scheduling, concurrency, strict source refs,
threshold behavior, failures, cancellation and note lifetime.
`test_atmosphere_observer_runtime.py` covers real remember/recall hooks, group
isolation, block/private/self exclusion and local tracing with forbidden sends.
`test_atmosphere_observer_report.py` checks threshold sensitivity without private
content output. Keep pytest `ATMOSPHERE_OBSERVER_ENABLED=false` before `.env`
loading. Provider smoke tests use invented data and disabled usage recording.

## 7. Wrong versus correct

Wrong: snapshot every incoming event, queue all snapshots, and repeatedly retry
old judgments. Correct: retain one dirty revision, capture current context only
when a slot is available, and finish when no new human message remains.

Wrong: lower a threshold inside the prompt and compare those scores as if they
were the same observations. Correct: keep scoring inputs unchanged and vary the
local threshold; human evaluation determines whether candidates fit the chat.

## Shared answer-source projection (2026-11-22)

The observer now reuses `runtime.account_roster_for_event` and
`transcript_prompt.history_from_context`. Supply the current group's actual
`GroupAccounts` instance; never create a separate account hash/key scheme.
Source authors, quote authors and actual mentions use that same account-label
namespace. Self identity and normalized timestamps come from transcript turns;
pending rows are still excluded. Preserve `reply_to` and real-at metadata.

`answer_policy.SOURCE_POLICY` is extracted verbatim from the live controller
policy and consumed by both paths. The full answer policy stays byte-identical.
Do not import answer-only output or tool instructions into the JSON observer.
Own-message `platform_note` accompanies the original, shares the existing 24000
source-character budget and exposes truncation. It does not prove actions beyond
what the recorded note states. Quote author absence stays an unknown account.

Successful private traces use `input_profile=transcript_sources_v1` to separate
new observations from the initial input. No extra retrieval, image request,
model round or generation pipeline is introduced. Source-window age, note TTL,
threshold, candidate selection and no-send behavior are unchanged.

Tests compare direct and observer account/name/self/time/text projections for
same-name members, renames and an imitation bot name; check quote/mention binding,
platform-note retention and its budget; retain group isolation, recall, busy
scheduling and forbidden-send integration tests. Input parity is not proof of
improved social judgment or a passing actual-send review.
