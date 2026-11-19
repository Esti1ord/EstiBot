# Logging Guidelines

## Search versus page-read outcomes (2026-11-19)

The existing `web_search_result` event includes fixed
`operation=search|read_url`; absent/invalid operation is unknown downstream.
Native `search_tool` and legacy search default to search; `read_url_tool` marks
read_url. JSONL sanitization and Prometheus labels preserve only this enum.
Search counters/histograms have the additional operation label; page-read errors
use `component=page_fetch`, leaving actual search errors in `component=search`.
Safe page errors (DNS, unsafe address, content type/encoding, redirects, size,
empty content and invalid read arguments) retain their fixed categories instead
of collapsing to search_failed. Unknown error strings still collapse. No query,
URL, group identifier or response body is added. Old events remain unclassified;
do not retrospectively count all search_failed events as search-engine failures.
Tests cover real facade emission, JSONL enum filtering and exported metric labels.

> How logging and operational metrics are done in this project.

---

## Overview

Runtime observability has two content-safe outputs:

1. JSONL runtime stats in `logs/runtime_stats.jsonl` via
   `qq_hermes_bridge/runtime_stats.py` sanitization helpers.
2. Prometheus-compatible text from `qq_hermes_bridge/metrics.py` exposed at
   `GET /metrics`.

Both outputs must avoid raw chat content, prompts, model outputs, OCR text,
search plans/queries/evidence, URLs, tokens, cookies, user identifiers, and full
provider responses.

Passive runtime observability also forbids raw group/process/thread identity.
`bridge_start`, ordinary bridge JSON/journal logs, runtime stats, search stats,
detailed health, and the passive admin runtime summary may use booleans, counts,
buckets, fixed enums, uptime, and module-minted safe hashes only; they must not
emit group/target/selected/allowed IDs, PID/PPID/process/thread/native/worker IDs,
handles, UUIDs, keys, or identifier values embedded in field names.

---

## Structured Logging

### Operational log retention (2026-11-16)

- Keep today and the previous 14 local calendar dates. Runtime, stats and content
  analysis writers use `log_retention.append_line`: directory-level `flock`,
  quick date rollover by rename, then append. No compression on the reply loop.
- `scripts/maintain-logs.py` expires dated archives and compresses closed daily
  files outside the writer lock. The user-systemd timer runs daily at 00:05 and
  five minutes after manager startup, with missed calendar runs persistent.
  A separate maintenance lock serializes multiple maintenance processes.
- `--migrate` is a one-time stopped-writer operation: stream mixed-date JSONL
  into today's active file and dated gzip archives, discarding dates older than
  the cutoff. Unknown timestamp lines inherit the last known date, initially
  file mtime. Publish archives before replacing sources. Failed publication
  preserves source data; interrupted publication may duplicate retained records.
- Reply traces retain their existing bounded names/size rotation. Filter records
  by date under the same directory lock used by `Store.write` and `Store.clear`,
  so cleanup cannot resurrect recalled traces. Legacy external-writer `.log`
  files only expire by inactive-file mtime; never rewrite a live external log.
- Reject symlinks/hardlinks; temporary/archive files are 0600. Only explicit log
  names and numeric trace directories are processed. Never sweep `logs/` broadly:
  memory/context, quotas, operator configuration, billing/availability SQLite,
  backup and research artifacts have separate owners. Shared system journal is
  not vacuumed or given a global retention change by this project task.
- Test boundary expiry, idempotency, actual compressed bytes, source preservation
  on failure, concurrent writer progress during compression, trace recall, and
  unrelated state survival in `test_log_retention.py`. Lock files are metadata,
  excluded from trace backup-count assertions.

- Provider billing observations use `model_usage` with a dedicated strict scalar
  allowlist: numeric token counts (never credential tokens), numeric costs/rates,
  fixed purpose/kind/phase/outcome/currency labels and module-minted route hashes.
  Observe each actual HTTP attempt once, including unknown-usage failures; parsing
  usage a second time must not record a second call. Missing cache fields remain
  unknown, currencies and reported/estimated money remain separate, and reasoning
  counts are an output subset. `logs/model_usage.sqlite3` retains content-free
  accounting across restarts. Existing admin access protects its report endpoint.
  Since the 2026-11-14 network repair, optional `error_type` is a fixed allowlisted
  DNS/TLS/connect/read/write/remote-protocol/timeout/invalid-JSON label, derived
  by `openai_compat.failure_type()` without exception messages or endpoint data.
  Preserve the existing `outcome` taxonomy and one record per actual attempt.
  Native traces carry the same safe label; old ledger rows without it remain valid.
  Accounting failures must not trigger generation retries. Official price
  snapshots must be dated and explicitly labelled as estimates; unknown relays
  cannot inherit official prices. See `docs/token-usage.md` for the full contract.

- The operational `/admin` UI lives in `qq_hermes_bridge/admin_dashboard.html`,
  loaded by `admin_view.py` at import. Its state refresh uses the existing
  reverse-WebSocket in-memory connection snapshot, never a OneBot RPC or model
  probe. Poll only state and aggregate usage while visible; contentful reply
  records require an explicit read. Render chat and diagnostic values with DOM
  text nodes, not HTML interpolation. Preserve successful data on refresh
  failures and label unknown costs/cache values separately from zero. Runtime
  counters are since startup; the usage ledger survives restarts. All admin
  routes retain existing access control. See `docs/admin-dashboard.md`.

- `availability.AvailabilityStore` owns content-free online/offline/unknown
  intervals in `logs/availability.sqlite3`, observed from reverse-WS transitions
  and a five-second lifespan checkpoint. First-heartbeat uncertainty, stale
  heartbeats and abrupt shutdown/suspend gaps must remain explicit; never extend
  the last online observation across an unmonitored gap. Model failures are
  separate from transport availability. The authenticated availability report
  is read-only and performs no OneBot or provider probes. Recording errors fail
  open. Disable `AVAILABILITY_ENABLED` in shared tests and use temporary owners
  in focused persistence tests.

### Availability persistence must not block transport (2026-11-02)

1. **Scope:** lifespan startup, five-second checkpoints and reverse-WS status
   callbacks enqueue snapshots; no filesystem or SQLite work runs on the loop.
2. **Signatures:** `AvailabilityRecorder.start(status)`, `submit(status)` and
   `stop(timeout=5)` own one daemon writer. Store `start/observe` accept optional
   `observed_at`; `observe(..., gap=True)` marks an explicitly lost span unknown.
3. **Contract:** one FIFO writer, at most 64 pending boolean-only snapshots,
   captured event-loop timestamps, unchanged tables/report/auth. Shutdown detaches
   callbacks and cancels checkpoints before a bounded off-loop writer join.
4. **Errors:** slow disk cannot block message receipt; overflow discards pending
   snapshots, keeps the latest and marks the discarded span `monitoring_gap`.
   Store errors remain fail-open. A writer still blocked after shutdown's join
   stays daemonized; incomplete persistence is recovered as unknown after restart.
5. **Cases:** normal transitions retain ordering; delayed writes retain original
   observation time; lost observations must never inflate online coverage.
6. **Tests:** `test_availability_recorder.py` blocks real lifespan persistence,
   checks loop responsiveness, timestamp/FIFO preservation, bounded overflow with
   unknown coverage, and stop ordering/deadline. Retain store/report/WS tests.
7. **Wrong vs correct:** calling `store.observe` or `store.start` in an async
   transport callback can stall the entire loop. Enqueue in the callback and let
   the one recorder serialize all writes and the terminal stop instead.

### SQLite connection lifetime (2026-11-03)

`sqlite3.Connection.__exit__` commits or rolls back; it does not close the
connection. Model usage writes use `with closing(connect(...)) as db, db:` so
the transaction exits before closure. Read-only ledger reports use `closing`.
The same lifetime contract applies to all style repository read/write, dynamic
read-only connector, migration and backup paths; setup failures close too.
Preserve transactions, group paths, permissions, schemas and result semantics.
`test_sqlite_connection_lifetime.py` keeps strong connection references and
asserts explicit close on success/failure, along with persisted write visibility.
Do not depend on garbage collection or treat a SQLite busy timeout as a wall-clock
bound for every native operation.

- Use `logging_utils.log()` for JSONL records.
- Route runtime stats through `runtime_stat()` / `emit_perf_stat()` in
  `qq_hermes_bridge/runtime.py` so `runtime_stats.sanitize_stat_fields()` can
  filter unsafe fields.
- Content analysis logs are separate and sensitive; do not mix them with runtime
  stats or Prometheus metrics.
- `REPLY_TRACE_ENABLED` explicitly enables contentful local receive-to-send
  diagnostics in `logs/reply_traces/<group>/chain.jsonl`. The switch defaults off
  and is forced off in shared pytest configuration. Trace events share the
  existing interaction hash and contain normalized messages, selected actions,
  model diagnostics, tools, editing and send outcomes; hidden reasoning and
  credentials are excluded. Manual authenticated admin routes expose timelines,
  while `/admin/state` exposes only configuration/error counts. No trace content
  enters passive logs or metrics. Per-group files rotate at 8 MiB with three
  backups; truncation and incomplete retention are explicit. Recalls clear the
  affected group's files and invalidate its in-flight trace context copies.
  Writer errors fail open; enabling tracing adds no model calls.
- Route ordinary bridge JSON/journal records through
  `runtime_stats.sanitize_passive_identifiers()` at the shared `runtime.log`
  boundary. This sanitizer is identifier-only so existing non-identifier log
  semantics remain intact. The explicitly enabled sensitive content-analysis
  append path is separate and must not be silently routed through it.
- `direct_reply_result` may include direct fast/strong-lane booleans and
  low-cardinality labels such as `direct_model_profile=standard|strong` and
  `direct_model_override=true|false`. These fields must not include raw model
  aliases, provider URLs, API-key env names, prompt/chat/OCR text, image URLs, or
  model output.
- Group-style learning observability may include only fixed mode/status/health
  enums, enabled/active booleans, bounded signal/speaker/token/task counts, schema
  version, and qualification/cache counters. Never emit source messages, learned
  card text, token text, HMAC speaker digests/secrets, group/user IDs, database or
  backup paths, migration content, SQL, prompt/reply text, or exception details.
- Style-learning Prometheus labels are fixed low-cardinality `mode` and `status`
  values only. Storage/migration/task failures normalize to fixed counters and
  remain additive/non-blocking.
- Per-user style observability follows the same rule and uses separate counters:
  fixed mode/status plus bounded profile/qualified/cache/task counts only. Never
  export raw user/group IDs, HMAC digests, nickname/preference/card values,
  interaction messages, expiry timestamps, database paths, or admin action input.
- Session-rhythm observability may expose enabled/state-count and fixed tempo/
  participation/length/expressiveness/heat/emotion bands plus bounded reset/expiry/
  suppress counters only. Never emit group/topic opaque keys, topics, messages,
  names/IDs, timestamps/deltas, cards, preferences, prompts, or replies.
- Naturalness-guard observability may expose fixed reason/action/stage, first-pass
  accepted/retry/success/failure/proactive-suppress counts, provider-budget
  exhaustion count, and repair-rate bucket only. Never emit prompt, draft/retry/
  final reply, recent-bot text, targeted instruction text, model/provider identity,
  exception, score, or context content.
- Feedback-learning observability may expose only fixed mode/signal/status enums,
  bounded event/aggregate/pending/expired/drop/task counts, booleans, and repair
  streak buckets. Never emit messages, replies, trace pairs, feature/preference
  names or values, HMAC/opaque keys, IDs, nicknames, topics, URLs, prompt/output,
  provider/model identity, SQLite paths, SQL, exact timestamps, or exception text.
- OCR scheduler runtime stats use only fixed
  `fetch|preprocess|local|provider|task|context_update` stages,
  `direct|background` routes, `admitted|stale|queue_full` statuses, and bounded
  queue-wait/pending/result-age numbers. Preprocess observations use fixed status/
  error/media enums, booleans, durations, and coarse byte/pixel/dimension/frame
  buckets only. Cache observations use fixed
  `reference|source_content|normalized_content` levels and
  `hit|miss|joined|stored` statuses plus bounded entry counts/durations. Never
  emit media references, hashes, exact dimensions, image/OCR/model content,
  provider/model/credential identity, group/user/message identifiers, or raw
  exceptions. Prometheus exports only those fixed labels and bounded histograms;
  Local OCR observations add only fixed status/error, duration, line/result/
  confidence buckets, prewarm boolean, `local|semantic_cache|none` inclusion
  source, bounded local/result/pending counts, continuation status/age/update
  boolean, and one direct semantic-overlap boolean. Background local context
  observations add only
  `updated|not_updated|stale|empty|error`, semantic-scheduled boolean, result-size
  bucket, result age, and duration. Semantic/local text, boxes, exact confidence,
  image identity, endpoint,
  credential, provider identity, and private identifiers remain forbidden. Admin
  exposes enabled/dependency/initialized/prewarmed/fixed-last-status booleans/enums,
  safe config limits, capacity/TTL fields, and bounded task/cache counts only.
- OCR semantic-skip Shadow observations may expose only fixed candidate/completed/
  error phase, `eligible|keep_semantic`, fixed rejection reason/request class, local
  char/line/confidence buckets, semantic status, exact/high/low/empty/error proxy,
  description-present boolean, bounded duration, and fixed aggregate counts. Never
  emit request/local/semantic text, descriptions, similarity scores, cue matches,
  references/hashes, provider/model/endpoint/credential identity, timestamps, or IDs.
  Admin must state `production_dispatch_unchanged=true`, content/identifiers hidden,
  persistence false, thresholds, and fixed counters only.
- Background semantic redundancy observations use the independent
  ocr_background_semantic_skip_shadow stat and
  qq_hermes_ocr_background_semantic_skip_shadow_* metric family. Their fixed
  request class is only background; the direct surface permits only
  text_only, visual, or ambiguous. Cross-surface values normalize to unknown.
  The background admin panel exposes configured/effective-active booleans and its
  own aggregate only. It never merges counters with the direct Shadow or emits
  local/semantic text, image identity, provider identity, timestamps, or IDs.
- Paired background confidence observations use the independent
  `ocr_background_confidence_shadow` stat and
  `qq_hermes_ocr_background_confidence_shadow_*` metric family. Allowed labels
  are only candidate/completed/error, `both_keep|treatment_only|both_eligible|control_only`,
  fixed control/treatment reasons, local buckets, semantic status/comparison and
  description boolean. Treatment-only comparison counts must remain separately
  attributable. Every new fixed label name must be registered in both the
  runtime-stat enum allowlist and the Prometheus low-cardinality label-name
  allowlist; otherwise the metric layer silently drops the dimension. Content,
  exact confidence, similarity, identity and per-event retention remain forbidden.
- Phase-17 owner errors add only fixed
  `candidate_owner|completion_owner|unknown` `error_stage`. They use the separate
  `qq_hermes_ocr_background_confidence_shadow_errors_total` family and must never
  increment completion, duration or description metrics. The offline live-gate
  evaluator may read exact timestamps transiently from the sanitized JSONL only to
  emit elapsed seconds/days; exact timestamps, input paths and per-event records
  remain forbidden. Its output is limited to schema/status, thresholds, counts,
  elapsed duration, Wilson numerator/denominator/lower bound and gate booleans.
- Phase-18 adds no runtime stat or metric. Its offline evaluator reads only the
  existing direct `ocr_semantic_skip_shadow` candidate/completed/error fields and
  `bridge_start` boundaries. Eligible outcomes are fixed visual, keep-semantic,
  non-cache, non-multi-image reasons; text/ambiguous/background controls never
  enter treatment counts. Output is limited to aggregate counts, elapsed duration,
  capture/semantic rates, projected wait, Wilson values and gate booleans, with no
  path, exact timestamp, content, ID or provider-route identity.
- Phase-21 also adds no runtime stat or metric. It reuses the exact Phase-18
  target-record and anonymous-pairing owner, emits visual-reference and
  ambiguous-treatment aggregates separately, and applies authorization only to
  the ambiguous arm. Visual samples cannot enter that arm's numerator,
  denominator, span or gate; output retains the same content/identity/path/time
  exclusions.
- Phase-24 local empty-stage attribution uses only the separate
  `ocr_local_empty_stage_shadow` stat with fixed `direct|background|unknown`
  route, `detector_empty|recognizer_empty|below_confidence|sanitizer_empty|
  diagnostic_unavailable` stage, diagnostic-availability boolean and
  `production_result_unchanged=true`. No OCR text, boxes, coordinates, exact
  confidence, image identity, private identifier, provider identity or exception
  may enter the stat, admin aggregate, metric or evaluator result.
- Phase 24C adds only `ocr_local_empty_native_shadow`, with the identical safe
  field/enum contract, beside the retained Phase-24 stat. It requires the
  default-off native-cohort flag, active local/legacy Shadow and enabled perf
  persistence. Reuse one observation; an observer exception or missing event
  becomes a fixed native unavailable sample. New emission failures cannot alter
  the legacy return or the OCR result. No new label values, image calls or
  duplicate old Prometheus counts are allowed.
- Native cohort evaluation uses only its fixed stat, with a distinct schema and
  repair anchor around the unchanged legacy formulas. No date filter, threshold
  override, old-sample backfill or silent evidence reset is allowed. Keep the
  cumulative legacy gate failed when historical errors remain. Admin exposes
  native configured/active booleans, not a second copy of the legacy counts.
- `/admin/feedback` returns only queued/disabled/busy/error, action, target, and
  `content_hidden`; it never echoes submitted feature/value or user/group identity.
  Runtime stats use the strict `feedback_learning` allowlist, while Prometheus
  labels use only fixed mode/signal/status/bucket values.

---

## Scenario: Prometheus `/metrics` Contract

### 1. Scope / Trigger

- Trigger: Adding/changing `/metrics`, `qq_hermes_bridge/metrics.py`, runtime
  stat names, queue/context gauges, or observability env vars.
- Why: Metrics are scraped by operations tools and must remain content-safe and
  low-cardinality.

### 2. Signatures

- FastAPI endpoint:
  ```python
  @app.get("/metrics", response_class=PlainTextResponse)
  async def prometheus_metrics() -> PlainTextResponse: ...
  ```
- Exporter module API:
  ```python
  metrics.configure(enabled: bool, include_group_id_label: bool) -> None
  metrics.generate_latest() -> str
  metrics.observe_runtime_stat(stat: str, fields: dict[str, Any]) -> None
  metrics.observe_runtime_counter(name: str, amount: int = 1) -> None
  metrics.record_queue_size(group_id: Any, kind: str, size: int | float) -> None
  metrics.set_context_messages(group_id: Any, count: int | float) -> None
  ```
- Search execution stat payloads:
  ```python
  runtime_stat(
      "web_search_stage",
      stage="primary|assist|fallback|page_fetch|followup|final",
      outcome="ok|failed|timeout|cache_hit|skipped|unknown",
      attempt_count=int,  # clamped to 0..64
  )
  runtime_stat(
      "web_search_orchestration",
      orchestrator_mode="v2",
      orchestrator_status="selected_v2|v2_unavailable",
      stop_reason=str,  # fixed allowlist only
      basic_credit_equivalent_attempts=int,  # clamped to 0..64
  )
  ```
- Phase 4 internal `SearchTransition` values are fixed content-free enums only:
  start; role/fetch/follow-up dispatch/admitted/failed; assessed; and fixed stop
  states. Transition tuples are test/debug contracts, not permission to emit
  arrays. Production telemetry continues to aggregate them into the existing
  allowlisted stage/outcome/count/stop fields.
- Content type:
  ```text
  text/plain; version=0.0.4; charset=utf-8
  ```

### 3. Contracts

Environment keys:

| Key | Default | Contract |
|---|---:|---|
| `PROMETHEUS_ENABLED` | `true` | Enables `GET /metrics`; disabled endpoint returns HTTP 404 |
| `PROMETHEUS_INCLUDE_GROUP_ID_LABEL` | `false` | When false, omit `group_id` labels from all metrics |
| `PARTICIPATION_SHADOW_ENABLED` | `false` | Enables only the local aggregate A4/A5 observer; never changes routing |
| `PARTICIPATION_SHADOW_ALLOWED_GROUP_IDS` | empty | Mandatory explicit opt-in allowlist; empty keeps Shadow inactive |
| `SOCIAL_ACTION_SHADOW_ENABLED` | `false` | Enables fixed-A5-speak ReplyBrief comparison only when participation Shadow is active |
| `ROLE_ACTION_SHADOW_ENABLED` | `false` | Enables role/action comparison only when participation and social-action Shadows are active |
| `OCR_LOCAL_EMPTY_STAGE_SHADOW_ENABLED` | `false` | Enables only same-call local empty-stage attribution when local OCR is active |
| `OCR_LOCAL_EMPTY_NATIVE_COHORT_ENABLED` | `false` | Enables the repaired-score cohort only with active legacy attribution and persistent perf stats; no OCR/reply change |

Metric contracts:

- Metric names are prefixed with `qq_hermes_`.
- OCR scheduling metrics are `ocr_scheduler_events_total`,
  `ocr_scheduler_queue_wait_seconds`, `ocr_scheduler_pending_tasks`, and
  `ocr_scheduler_context_result_age_seconds`; labels are limited to fixed
  stage/route/status enums.
- OCR semantic-skip Shadow metrics are
  `ocr_semantic_skip_shadow_candidates_total`,
  `ocr_semantic_skip_shadow_completions_total`,
  `ocr_semantic_skip_shadow_local_buckets_total`,
  `ocr_semantic_skip_shadow_duration_seconds`, and
  `ocr_semantic_skip_shadow_descriptions_total`. Labels are fixed decision/reason/
  request-class/status/comparison/bucket enums only; event identity and every
  content-bearing value are forbidden.
- Background semantic redundancy metrics use the same fixed candidate,
  completion, local-bucket, duration, and description suffixes under the separate
  ocr_background_semantic_skip_shadow_* family. Direct and background request
  classes have disjoint allowlists; event identity and every content-bearing
  value are forbidden.
- Paired confidence metrics are
  `ocr_background_confidence_shadow_candidates_total`,
  `ocr_background_confidence_shadow_completions_total`,
  `ocr_background_confidence_shadow_local_buckets_total`,
  `ocr_background_confidence_shadow_duration_seconds`,
  `ocr_background_confidence_shadow_descriptions_total`, and the separate
  `ocr_background_confidence_shadow_errors_total`. Candidate/completion labels are
  limited to the fixed eligibility-pair, control/treatment reason, bucket,
  semantic-status and comparison enums; the error family accepts only fixed
  `error_stage`. An error record never creates completion/duration/description
  samples. The metric registry label-name allowlist and runtime-stat field/enum
  allowlists must be updated together and tested for hostile fallback to `unknown`.
- Local OCR metrics are `ocr_local_events_total`,
  `ocr_local_duration_seconds`, `ocr_local_buckets_total`,
  `ocr_local_direct_inclusions_total`,
  `ocr_local_direct_semantic_overlap_total`,
  `ocr_semantic_continuations_total`,
  `ocr_local_context_updates_total`,
  `ocr_local_context_semantic_continuations_total`,
  `ocr_local_context_result_buckets_total`,
  `ocr_local_context_update_duration_seconds`, and
  `ocr_local_context_result_age_seconds` plus bounded continuation
  capacity/latency/result aggregates. Labels are fixed
  route/status/error/bucket/inclusion enums only; text, boxes, hashes, references,
  exact dimensions/confidence, providers, endpoints, credentials, and IDs are
  forbidden.
- Phase-24 adds only
  `ocr_local_empty_stage_shadow_events_total`, labeled by fixed route, fixed
  stage and `available|unavailable`. It is independent from ordinary local OCR
  success/error metrics and cannot be used as a runtime dispatch decision.
- OCR normalization/cache metrics are `ocr_preprocess_events_total`,
  `ocr_preprocess_duration_seconds`, `ocr_preprocess_buckets_total`,
  `ocr_preprocess_media_total`, `ocr_preprocess_flags_total`,
  `ocr_cache_events_total`, `ocr_cache_duration_seconds`, and
  `ocr_cache_entries`. They use only fixed enums/coarse buckets and never
  expose hashes, bytes, references, exact dimensions, prompts, provider identity,
  or OCR text.
- Participation Shadow metrics contain only fixed arm/agreement/role/reason/
  intervention labels and bounded latency. They never include group/user IDs,
  speaker aliases, text, URLs, prompts, exceptions or per-window records.
- Social-action Shadow metrics contain only eligibility/production strata,
  control/treatment mode, changed field names, exact-match/role-consistency
  status and bounded latency. They never export a `ReplyBrief`, topic or group
  label.
- Role-action Shadow metrics contain only fixed production strata, immediate
  role, control/treatment mode, reconciliation outcome, changed field,
  before/after consistency and bounded latency. They never export a brief,
  content, identifier, exception or group label.
- Labels are allowlisted and low-cardinality only:
  `route`, `result`, `type`, `status`, `component`, `error_type`, optionally
  `group_id`; search reply quality may additionally use fixed assessment,
  follow-up yes/no, page-fetched yes/no, bounded source-count bucket, trace mode,
  trace-attached yes/no, and artifact-stripped yes/no labels.
- Search quality observations never include a search query/plan, evidence text,
  URL, numeric rank/score, provider name/topology, model output, or final body.
  `web_search_reply_quality` records only the fixed low-cardinality fields above.
- Search execution telemetry uses separate explicitly allowlisted
  `web_search_stage` and `web_search_orchestration` records. Stage is limited to
  `primary|assist|fallback|page_fetch|followup|final`; outcomes, stop reasons,
  v2 readiness statuses, counts, and count buckets are fixed. Do not emit provider
  names/topology, arrays, queries, URLs, evidence, endpoints, credential env
  names/values, prompts, IDs, or bodies.
- The basic credit-equivalent counter is locally computed from dispatched Tavily
  `basic` request attempts. It is a bounded cost proxy, not provider billing.
- Canonical ownership of that counter is
  `search/providers/tavily.py`: configuration, credential, query, and endpoint
  failures before HTTP dispatch remain zero; timeout, transport, HTTP, JSON,
  shape, empty, and successful outcomes after dispatch retain one attempt. Every
  cache/circuit/orchestrator boundary preserves the canonical summary safely.
- The plan-level orchestrator must not increment cost merely because it invoked
  the primary provider boundary. It may aggregate only the exact canonical
  provider execution-summary count, clamped to one per call. This preserves zero
  for credential/config/query/endpoint failures before HTTP dispatch and one for
  dispatched success/failure/timeout/late responses.
- A trusted per-provider cache/coalesced hit reports fixed `cache_hit`, zero
  provider/follow-up attempts, and zero Tavily dispatch-equivalent cost. Only
  aggregated stage/outcome/count data may leave the module. Never emit cache
  keys, route identities, policy versions/classes, queries, filters, expiry
  timestamps, waiter/owner thread IDs, or in-flight/cache contents.
- Circuit observability may expose only fixed `closed|open|half_open`, fixed
  failure class, bounded consecutive count, probe boolean, and rounded bounded
  remaining cooldown. Never expose route/provider identity, absolute probe time,
  query, URL/evidence, endpoint, credential env name/value/hash, response, caller,
  plan, exception, or thread identity. A circuit rejection contributes zero
  provider attempts and zero Tavily cost.
- `SearchRuntime` is the sole search observer. It emits exactly one allowlisted
  result record, fixed stage records, and one orchestration record per outcome;
  observer exceptions never affect the reply path.
- Orchestrator mode is fixed `v2`; status is `selected_v2|v2_unavailable`.
  Do not export transition arrays, stack identities, credential slots/values,
  runtime artifact data, identifiers, or any shadow/alternate-engine state.
- Admin may show only fixed v2 status, safe canonical per-role readiness/health/
  circuit, bounded page status, and cache-policy presence. It never emits role
  aliases, endpoint, credential identity/value, query/evidence, response,
  absolute cooldown, thread, plan, caller, or artifact data.
- `web_search_reply_quality.false_refusal_proxy` is a boolean derived after
  visible-output cleanup. It is true only for sufficient/qualified evidence plus
  an approved deterministic refusal phrase; it never emits reply text and is not
  a substitute for the labeled evaluator.
- Unsafe label names/values are dropped or normalized to `unknown`.
- Metrics observation must be additive to JSONL stats; a metrics bug must not
  prevent JSONL logging or message processing.
- Do not add `prometheus-client` unless deployment docs and dependency handling
  are updated; the current exporter is dependency-free by design.

### 4. Validation & Error Matrix

| Condition | Expected behavior |
|---|---|
| `PROMETHEUS_ENABLED=false` | `/metrics` raises HTTP 404 |
| `PROMETHEUS_INCLUDE_GROUP_ID_LABEL=false` | Output contains no `group_id` label |
| `PROMETHEUS_INCLUDE_GROUP_ID_LABEL=true` | Safe numeric group IDs may appear as labels |
| Unsafe label field like `token` or `url` | Field is not exported |
| Local OCR field contains text/hash/reference/provider/endpoint/ID | Field is absent from JSONL, metrics, and admin |
| Local/continuation enum is outside its allowlist | Normalize to `unknown`; never export raw value |
| Local empty-stage Shadow is disabled or local OCR is disabled | Emit no Phase-24 event and do not attach the vendor probe |
| Empty-stage probe/observer is unavailable or raises | Preserve the exact local OCR result; use fixed unavailable/error accounting only |
| Semantic-skip Shadow receives a private request/local/semantic sentinel | Only fixed decision/bucket/comparison survives |
| Shadow is disabled or observer raises | No candidate/control effect; semantic dispatch and reply path continue |
| Unsafe label value like URL/token text | Value becomes `unknown` or is omitted |
| Metrics observation raises internally | Runtime logs a safe `metrics_*_error`; main path continues |
| Search stage/outcome/stop/v2-readiness value is outside its allowlist | Normalize to `unknown` or omit according to the field contract; never export the raw value |
| Search attempt value is negative, non-numeric, or above the bound | Safely coerce and clamp to `0..64` |
| Provider request fails before actual HTTP dispatch | Local basic credit-equivalent attempt count remains zero |
| Provider request was dispatched and later times out | Preserve the content-free provider/query attempt count |
| Orchestrator invokes Tavily adapter but adapter rejects before HTTP dispatch | Keep plan-level basic credit-equivalent count at zero |
| Response is late after a dispatched Tavily request | Discard evidence but retain the bounded dispatch count |
| Provider returns a SearchResponse subclass/forged summary | Ignore its cost metadata |
| Trusted cache/coalesced hit | Emit `cache_hit` with zero attempts/cost; do not expose key or hit kind beyond the fixed outcome |
| Untrusted copied/pickled/forged cache response | Treat as an ordinary untrusted provider response, never a cache hit |
| Startup record is emitted | Include `target_group_configured` and `allowed_group_count`; omit PID and all raw group IDs |
| Runtime field key is `group_id`, `allowed_ids`, `group_uuid`, `threadNumber`, `tid`, `process_handle`, `workerId`, or a case/punctuation variant | Drop it recursively |
| Field name embeds the raw identity such as `group_101` | Drop it |
| Mapping key is a `str` subclass or non-string object | Do not invoke/coerce it; drop the field |
| `interaction_id` or `user_hash` contains arbitrary text | Drop it; accept only the exact module-minted lowercase hex shape |
| Ordinary passive nested log contains an identifier alias | Remove that field recursively before `logging_utils.log` |
| Default Prometheus group-label setting is false | Omit `group_id`; explicit opt-in remains metrics-only and does not relax JSONL/admin rules |
| Open/half-open circuit rejects admission | Record only fixed failure/outcome and zero attempt/cost; never emit route or cooldown timestamp |

### 5. Good/Base/Bad Cases

- Good: map existing `runtime_stat("route_decision", ...)` to
  `qq_hermes_messages_total{route,result}`.
- Base: add a new low-cardinality `status` label for a new component.
- Base: export a dispatched Tavily basic attempt as a local cost proxy while
  clearly avoiding any provider-billing claim.
- Bad: export message text, prompt text, query strings, user hashes, raw errors,
  image URLs, or unbounded IDs as labels.
- Bad: place provider names, credential environment names, endpoint identities,
  arrays, or raw readiness values in search telemetry.
- Bad: pseudonymize an unnecessary passive group ID, trust a key's `__str__`,
  allow `group_uuid` because it is nonnumeric, or clean runtime_stats while
  leaving the ordinary bridge journal unsanitized.
- Offline evaluator output is aggregate-only JSON: schema/case/category counts,
  per-dimension scores, overall, bounded median/p95 cost, and failure case ID plus
  dimension. Never print fixture user text, query, plan, evidence, URL, provider
  script/body, model reply, credentials, or raw validation exception.
- Canary CLI/report output is a stricter fixed aggregate schema: tool version,
  overall/stage/status/error enums, pass booleans, bounded request/result/source/
  cost counts, assessment/stop enums, duration buckets, replay median/p95,
  readiness/counts, and honest revision/dirty state. Never output internal query,
  URL/evidence, provider name/body, endpoint, credential env/value/hash, group/
  plan/caller IDs, prompt/model/QQ data, exception, or arbitrary injected fields.
- Role labels `primary|assist|fallback` and fixed stage names are routing enums,
  not provider identities. Official report leakage tests scan rendered markdown
  and JSON, allowing only the ISO report date/revision shapes explicitly defined.

### 6. Tests Required

- `tests/test_metrics_module.py` must assert:
  - Prometheus text includes expected metric names and types.
  - `group_id` is omitted by default.
  - `group_id` appears only when explicitly enabled.
  - unsafe labels/values are not emitted.
  - search stages, stop reasons, v2 readiness states, and local credit-equivalent
    attempts accept only their explicit allowlists.
  - `/metrics` returns plaintext when enabled and 404 when disabled.
  - local OCR and semantic continuation metrics expose only fixed buckets/statuses;
    injected text/hash/reference/provider/endpoint/identifier sentinels are absent.
  - semantic-skip Shadow candidate/completion metrics normalize hostile enums,
    keep direct/background metric families and request classes disjoint, and omit
    injected request/local/semantic/description/identifier content.
- Runtime privacy tests must fresh-import both `qq_hermes_bridge.runtime` and the
  root `bridge.py` exec/global module with sentinel PID/group values; capture
  startup and rendered logs and assert no sentinel/identifier field survives.
  Add nested/case/punctuation/field-name/hostile-key alias matrices, safe-hash
  shape tests, detailed health/admin passive shapes, active group-control parity,
  and default-off versus explicit metrics opt-in coverage.
- Runtime validation:
  ```bash
  ./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py scripts/sync_people_from_qqdocs.py
  GROUP_IDS=101,202 ./venv/bin/python -m pytest tests -q
  ```

### 7. Wrong vs Correct

#### Wrong

```python
# Do not export high-cardinality or sensitive labels.
metrics.counter("messages_total", "...", user_hash=user_hash, query=user_query)
```

#### Correct

```python
# Export only route/status style labels; omit group_id unless explicitly enabled.
metrics.observe_runtime_stat("route_decision", {"route": "direct", "queued": True})
```


## Scenario: Local admin `/admin` contract

### 1. Scope / Trigger

- Trigger: Adding/changing local admin pages, runtime-state endpoints, model-routing
  dashboards, queue/context inspectors, or prompt/context composition views.
- Why: The bridge may bind `0.0.0.0`; admin data is operationally useful but can
  reveal sensitive chat, provider, or prompt information if exposed raw.

### 2. Signatures

- FastAPI endpoints live in `qq_hermes_bridge/runtime.py`:
  ```python
  @app.get("/admin", response_class=HTMLResponse)
  async def admin_page(req: Request) -> HTMLResponse: ...

  @app.get("/admin/state")
  async def admin_state(req: Request, group_id: int | None = None) -> dict[str, Any]: ...
  ```
- Reusable HTML/sanitization helpers live in a focused module such as
  `qq_hermes_bridge/admin_view.py`:
  ```python
  def safe_model_provider_details(model: Any, provider: Any) -> dict[str, Any]: ...
  def summarize_context(messages: Iterable[Mapping[str, Any]], summaries: Iterable[Any]) -> dict[str, Any]: ...
  def build_context_composition_overview(...) -> dict[str, Any]: ...
  def build_admin_html() -> str: ...
  ```
- Access guard:
  ```python
  def require_admin_access(req: Request) -> None: ...
  ```

### 3. Contracts

Admin access contract:

| Request source | Expected behavior |
|---|---|
| Loopback client (`127.0.0.0/8`, `::1`, `localhost`) | Allow without token |
| Non-loopback client with valid `BRIDGE_INBOUND_TOKEN` via `Authorization: Bearer ...` or `X-Bridge-Token` | Allow |
| Non-loopback client without valid token | HTTP 403 |

`GET /admin` contract:

- Returns dependency-free HTML/CSS/JS unless a frontend stack is intentionally
  introduced and documented.
- Fetches JSON from `/admin/state`; it must not inline runtime secrets or raw
  prompt/context content.

`GET /admin/state` contract:

- May include content-safe fields such as:
  - runtime status, PID, start time, uptime, enabled flags, queue counts, worker
    counts, inflight counts, and integer counters;
  - text-backend status under `model_routing`, including the fixed display label,
    normalized transport, `strict_http`, and nested primary/fallback/direct HTTP
    `configured`/`ready` booleans;
  - primary/selected/fallback model/provider display labels after redaction;
  - OCR enabled/configured booleans, safe model/provider labels, and safe OCR
    status fields such as active reference/content inflight counts, task/cache
    counts, preprocess availability, bounded preprocess/provider capacity,
    normalization limits, and cache TTL/max-entry limits;
  - web-search enabled/configured/ready booleans and configured provider count,
    without provider endpoints, API-key env names, queries, URLs, evidence,
    provenance, or ranking scores;
  - group counts, queue sizes, context message counts, summary counts, stored text
    lengths, and prompt-section metadata;
  - `prompt_composition` as the canonical prompt-composition payload, with
    `context_composition` retained only as a compatibility alias while older UI or
    tests still expect it;
  - prompt composition section keys/titles/source/priority/budgets and static
    summaries.
- Must not include raw chat text, prompt bodies, model outputs, OCR text, provider
  URLs, API key env names/values, tokens/cookies, image URLs, full provider
  responses, local secret config paths, raw user identifiers, or nicknames.
- HTTP `configured` means the runtime has a supported provider, model, base URL,
  and API-key environment-variable name. HTTP `ready` additionally means the
  route is enabled and that environment variable currently has a non-empty value.
  These fields are configuration readiness only; `/admin/state` must not perform
  a live provider health request.
- The page must identify the text backend as `Direct HTTP API` and contain no
  process-fallback or external model-session controls.
- OCR must remain a separately labeled routing/configuration panel; text HTTP
  status must not imply that OCR uses the same transport.
- Internal counter keys use `model_errors`; user-facing admin labels use
  backend-neutral wording such as `模型/API 调用错误`.

### 4. Validation & Error Matrix

| Condition | Expected behavior |
|---|---|
| `/admin` requested from loopback | HTML response |
| `/admin/state` requested from loopback | JSON response with `ok: true` |
| `/admin/state` requested remotely without token | HTTP 403 |
| `/admin/state` requested remotely with valid bridge token | JSON response with `ok: true` |
| Model/provider label looks like URL, token, API key, or local path | Return `[redacted]` and redaction flag |
| Recent context contains chat text, user ids, nicknames, image URLs, or OCR text | Return counts/lengths only; raw values absent from serialized JSON |
| Prompt composition is requested | Return concise `prompt_composition` section metadata/static summaries only; no section body text |
| Strict text HTTP config has model/provider/URL/API env name and a non-empty API key value | Corresponding HTTP status reports `configured: true`, `ready: true` |
| HTTP config has an API env name but its value is empty/missing | Report `configured: true`, `ready: false`; do not return the env name |
| Strict HTTP mode is active | Report `Direct HTTP API` and `strict_http: true`; omit process/session fields |
| Admin page shows metric trends | Compute short-lived client-side deltas from the current and previous safe `/admin/state` payload; do not persist or add server-side history unless separately specified |
| Admin page shows JSON details | Render only the content-safe `/admin/state` payload; do not fetch or inline raw runtime stores |

### 5. Good/Base/Bad Cases

- Good: `/admin/state` reports `recent_message_count`, `summary_total_chars`,
  `group_model_override_count`, and prompt section `budget_chars` without exposing
  the underlying messages, summaries, or prompts.
- Good: report `http.primary.ready: true` after checking the configured secret in
  process memory, without serializing the secret or its environment-variable name.
- Good: the admin page labels the section as "prompt composition" / `输入给机器人的提示词组成概览`, uses compact tables or chips, and keeps longer debugging detail in the already-safe JSON panel.
- Base: A local browser on `127.0.0.1` opens `/admin`, selects a group, and polls `/admin/state?group_id=<id>`.
- Bad: Publishing `/admin/state` on `0.0.0.0` without loopback/token protection.
- Bad: Showing provider base URLs, API env var names, user ids, image URLs, full
  prompt sections, or chat snippets in the admin page for debugging convenience.
- Bad: probing the upstream model API on every five-second admin refresh or
  adding process or external model-session controls to the independent runtime.

### 6. Tests Required

- `tests/test_admin_routes.py` must assert:
  - `/admin` and `/admin/state` routes are registered;
  - `/admin` returns local dependency-free HTML;
  - `/admin/state` contains runtime/model/`prompt_composition` top-level shapes and
    may keep `context_composition` as a compatibility alias;
  - strict HTTP state includes Direct HTTP API wording and primary/fallback/direct
    configuration readiness, with no process/session fields;
  - non-loopback requests require a valid bridge token;
  - serialized JSON excludes raw chat text, summaries, OCR text, provider URLs,
    API env names, tokens, nicknames, raw user ids, and image URLs;
  - prompt composition sections expose concise metadata only, not `body` or raw `text`;
  - the HTML contains realtime connection status, group selector, metric trend cards,
    and a read-only JSON panel backed only by `/admin/state`.
  - the HTML labels OCR as independent and uses model/API-neutral error wording.
- Runtime validation:
  ```bash
  ./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
  ./venv/bin/python -m pytest tests/test_admin_routes.py tests/test_inbound_auth.py tests/test_metrics_module.py -q
  ```

### 7. Wrong vs Correct

#### Wrong

```python
@app.get("/admin/state")
async def admin_state() -> dict[str, Any]:
    return {
        "provider_url": PRIMARY_MODEL_BASE_URL,
        "api_key_env": PRIMARY_MODEL_API_KEY_ENV,
        "recent_messages": list(_recent_messages_by_group[TARGET_GROUP_ID]),
        "prompt": build_prompt(...),
    }
```

#### Correct readiness payload

```python
config = primary_text_http_config_for_group(group_id)
return {
    "text_backend": "Direct HTTP API",
    "strict_http": True,
    "http": {"primary": text_http_config_status(config)},
}
```

The helper may inspect the configured environment variable in process memory,
but only its boolean readiness result crosses the `/admin/state` boundary.

#### Correct route boundary

```python
@app.get("/admin/state")
async def admin_state(req: Request, group_id: int | None = None) -> dict[str, Any]:
    require_admin_access(req)
    return {
        "runtime": {"status": "running", "uptime_seconds": uptime_seconds},
        "model_routing": {"primary": admin_view.safe_model_provider_details(PRIMARY_MODEL, PRIMARY_MODEL_PROVIDER)},
        "context_composition": admin_view.build_context_composition_overview(...),
        "safety": {"prompt_text_hidden": True, "provider_urls_hidden": True},
    }
```


## Scenario: Admin memory/self-learning management contract

### 1. Scope / Trigger

- Trigger: Adding/changing admin memory curation endpoints, `admin_memory.py`,
  self-learning storage fields, or the `/admin` memory management UI.
- Why: Admin memory curation intentionally edits prompt-affecting runtime data. The
  surface must remain local/token-protected, must not leak unrelated chat or raw
  identifiers, and must not make sensitive learned content more likely to enter
  prompts.

### 2. Signatures

- FastAPI endpoints live in `qq_hermes_bridge/runtime.py` and must call
  `require_admin_access(req)` before reading or mutating storage:
  ```python
  @app.get("/admin/memory")
  async def admin_memory_list(req: Request, group_id: int | None = None) -> dict[str, Any]: ...

  class AdminMemoryAddRequest(BaseModel):
      group_id: int | None = None
      entry_type: str = "memory"
      text: str
      weight: float = 1.0

  @app.post("/admin/memory/add")
  async def admin_memory_add(req: Request, payload: AdminMemoryAddRequest) -> dict[str, Any]: ...

  class AdminMemoryDeleteRequest(BaseModel):
      group_id: int | None = None
      entry_id: str
      mode: str = "disable"

  @app.post("/admin/memory/delete")
  async def admin_memory_delete(req: Request, payload: AdminMemoryDeleteRequest) -> dict[str, Any]: ...

  class AdminMemoryStrengthenRequest(BaseModel):
      group_id: int | None = None
      entry_id: str
      amount: int = 1

  @app.post("/admin/memory/strengthen")
  async def admin_memory_strengthen(req: Request, payload: AdminMemoryStrengthenRequest) -> dict[str, Any]: ...
  ```
- Admin helper API lives in `qq_hermes_bridge/admin_memory.py`:
  ```python
  def list_memory_entries(group_id: int, *, group_config_dir: Path, config: self_learning.SelfLearningConfig) -> dict[str, Any]: ...
  def add_manual_entry(group_id: int, *, entry_type: str, text: str, weight: float, group_config_dir: Path, config: self_learning.SelfLearningConfig, now: float | None = None) -> dict[str, Any]: ...
  def delete_or_disable_entry(group_id: int, *, entry_id: str, mode: str, group_config_dir: Path, config: self_learning.SelfLearningConfig) -> dict[str, Any]: ...
  def strengthen_entry(group_id: int, *, entry_id: str, amount: int, group_config_dir: Path, config: self_learning.SelfLearningConfig) -> dict[str, Any]: ...
  ```
- Self-learning storage helpers in `qq_hermes_bridge/self_learning.py` expose the
  existing per-group JSON store to admin code:
  ```python
  def load_learning_data_for_group(group_id: int, *, group_config_dir: Path, config: SelfLearningConfig) -> dict[str, Any]: ...
  def save_learning_data_for_group(group_id: int, data: dict[str, Any], *, group_config_dir: Path, config: SelfLearningConfig, now: float | None = None) -> None: ...
  ```

### 3. Contracts

Admin access and UI contracts:

- `/admin/memory*` endpoints use the same loopback-or-valid-`BRIDGE_INBOUND_TOKEN`
  access contract as `/admin` and `/admin/state`.
- `/admin` may include a dependency-free memory management panel that fetches
  `/admin/memory?group_id=<id>` and posts JSON to the mutation endpoints.
- `/admin/state` may include only a `memory_management` summary such as total,
  active, disabled, manual, self-learning, and strengthened counts. It must not
  include memory previews or raw stored text.

Storage contract:

- The per-group `self_learning.json` shape remains backward-compatible:
  ```json
  {
    "version": 1,
    "group_id": 101,
    "samples": [{"ts": 1.0, "text": "auto learned text", "source": "auto"}],
    "manual_entries": [{"id": "manual:...", "ts": 1.0, "text": "curated hint", "entry_type": "memory", "source": "admin", "enabled": true, "weight": 1.0, "reinforcement": 0}]
  }
  ```
- `samples` are auto-collected self-learning entries; `manual_entries` are
  operator-curated entries. Missing `manual_entries` must load as `[]`.
- Soft-disabled entries carry `enabled: false`, `disabled: true`, or
  `status: "disabled"`; prompt injection and recollection of the exact disabled
  sample text must skip them.
- Strengthened auto samples carry `admin_strengthened: true`, `reinforcement`, and
  `weight`; they may be injected as bounded admin-curated hints only when not
  disabled.
- Legacy entries without stored IDs may receive their generated admin ID before a
  mutation so lookup remains stable after normalization.

Response contract:

- `GET /admin/memory` returns `ok`, `group_id`, `entries`, `summary`, `limits`, and
  `safety`.
- Each entry includes only safe metadata: generated/stored `id`, `group_id`,
  `type`, `source`, `storage`, `status`, short `preview`, char counts, timestamp,
  numeric `weight`/`reinforcement`, and supported `operations`.
- Previews are short and sanitized; URL/CQ-code content is stripped or redacted,
  raw numeric identifiers are redacted/rejected, and unrelated runtime chat buffers
  are never read for this endpoint.
- Mutation success returns `ok: true`, `action`, the affected serialized `entry`,
  and updated `summary`.

### 4. Validation & Error Matrix

| Condition | Expected behavior |
|---|---|
| Non-loopback request to any `/admin/memory*` endpoint without valid token | HTTP 403 |
| `group_id` missing | Use `TARGET_GROUP_ID` |
| `group_id` is non-integer or `<= 0` | HTTP 400 `invalid group_id` |
| `entry_type` outside `prompt_guidance`, `memory`, `self_learning` and aliases | HTTP 400 `invalid entry_type` |
| Manual text shorter than 2 chars or longer than 600 chars | HTTP 400 |
| Manual text contains CQ code, URL, raw numeric identifier, token/API-key/password/cookie marker, or redaction-shaped secret/path/host | HTTP 400 |
| `weight` is non-numeric, NaN/Infinity, `< 0.1`, or `> 20` | HTTP 400 `invalid weight` |
| `mode` is not `disable` or `delete` | HTTP 400 `invalid mode` |
| `entry_id` is malformed | HTTP 400 `invalid entry_id` |
| `entry_id` is valid-shaped but not found | HTTP 404 `entry not found` |
| Strengthen `amount` is not an integer from 1 to 20 | HTTP 400 `invalid amount` |
| Strengthening a disabled entry | HTTP 400 `entry disabled` |
| Strengthening an entry whose preview is redacted/sensitive | HTTP 400; do not increase prompt weight |
| Delete mode `disable` | Soft-disable and keep the entry in storage/list with `status: disabled` |
| Delete mode `delete` | Remove only the selected entry from its collection |
| Disabled sample text appears again in collection path | Return `False`; do not create a new active duplicate |

### 5. Good/Base/Bad Cases

- Good: A local admin adds `entry_type="prompt_guidance"`, text `遇到求助先给结论`,
  and weight `2`; `/admin/memory` returns a `manual:` entry with a short preview,
  and prompt injection may include it as an `人工提示` line within
  `SELF_LEARNING_MAX_PROMPT_CHARS`.
- Good: A learned sample containing an inappropriate meme is disabled; the list
  still shows it as disabled for audit, prompt injection skips it, and collecting
  the same exact text later does not reactivate it.
- Good: A legacy learned sample without an `id` can be strengthened or disabled
  because the admin helper preserves the generated `sample:<hash>` ID before save.
- Base: `GET /admin/memory?group_id=101` returns counts and previews for only
  that group's `self_learning.json` file.
- Bad: Exposing full chat buffers, QQ user IDs, nicknames, provider URLs, API env
  names, tokens, or prompt bodies through `/admin/state`, `/admin/memory`, or the
  admin HTML.
- Bad: Strengthening redacted/sensitive content such as a token-shaped sample,
  because that can promote leaked secrets into future prompts.
- Bad: Treating `delete` as a broad cleanup command; it must affect only the
  selected `entry_id` and collection.

### 6. Tests Required

- `tests/test_admin_routes.py` must assert:
  - `/admin/memory`, `/admin/memory/add`, `/admin/memory/delete`, and
    `/admin/memory/strengthen` routes are registered;
  - non-loopback requests require a valid bridge token for list and all mutations;
  - `/admin` contains the dependency-free memory management panel and fetch/post
    paths, with no external script/link dependency;
  - `GET /admin/memory` serializes learned samples as short safe previews and does
    not emit URLs, raw user identifiers, API env names, tokens, or unrelated chat;
  - add, strengthen, soft-disable, and hard-delete return expected actions,
    counters, status, and weight/reinforcement changes;
  - sensitive manual input, non-finite weights, sensitive strengthen targets, and
    invalid IDs/modes/amounts fail safely;
  - legacy generated IDs stay usable after mutation/save normalization.
- `tests/test_self_learning.py` must assert:
  - disabled samples are skipped by prompt context;
  - exact disabled text is not recollected as a new active sample;
  - unrelated new samples still collect after a disabled sample exists.
- Runtime validation:
  ```bash
  ./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
  ./venv/bin/python -m pytest tests/test_admin_routes.py tests/test_self_learning.py tests/test_bridge_self_learning.py -q
  ./venv/bin/python -m pytest tests/test_inbound_auth.py tests/test_metrics_module.py -q
  ```

### 7. Wrong vs Correct

#### Wrong

```python
@app.post("/admin/memory/strengthen")
async def admin_memory_strengthen(payload: dict[str, Any]) -> dict[str, Any]:
    # No admin guard, no ID validation, and may promote leaked tokens into prompts.
    item = find_by_text(payload["text"])
    item["weight"] = 999
    return {"ok": True, "item": item}  # leaks raw text and storage shape
```

#### Correct

```python
@app.post("/admin/memory/strengthen")
async def admin_memory_strengthen(req: Request, payload: AdminMemoryStrengthenRequest) -> dict[str, Any]:
    require_admin_access(req)
    try:
        return admin_memory.strengthen_entry(
            admin_memory.group_id_or_default(payload.group_id, target_group_id=TARGET_GROUP_ID),
            entry_id=payload.entry_id,
            amount=payload.amount,
            group_config_dir=GROUP_CONFIG_DIR,
            config=SELF_LEARNING_CONFIG,
        )
    except admin_memory.AdminMemoryNotFound as exc:
        raise HTTPException(status_code=404, detail="entry not found") from exc
    except admin_memory.AdminMemoryError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
```

---

## Scenario: Reply latency observability and direct prompt profiles

### 1. Scope / Trigger

- Trigger: Adding/changing reply latency stats, Prometheus mappings,
  direct/proactive queue scheduling metrics, OCR wait metrics, outbound send
  metrics, direct prompt profiles, total prompt budgets, or admin latency/prompt
  metadata.
- Why: Reply-speed work crosses runtime scheduling, prompt rendering, metrics,
  runtime stats, admin state, config, and tests. These layers must share one
  content-safe contract so speed diagnostics cannot leak prompts, chat content,
  media URLs, provider URLs, API key env names/values, or model output.

### 2. Signatures

Runtime/config globals and helper calls:

```python
DIRECT_PROMPT_PROFILE: str  # "fast" | "rich" | "auto"
DIRECT_PROMPT_TOTAL_BUDGET_CHARS: int
DIRECT_COALESCE_WINDOW_MS: int
PERF_OBS_SAMPLE_RATE: float
OCR_DIRECT_PROMPT_WAIT_MS: int

prompt_service.normalize_direct_prompt_profile(profile: object) -> str
prompt_service.resolve_direct_prompt_profile(profile: object, *, user_text: object = "") -> str
prompt_service.render_prompt(request: PromptRequest, ...) -> RenderedPrompt
emit_perf_stat(stat: str, **fields: Any) -> None
metrics.observe_runtime_stat(stat: str, fields: dict[str, Any]) -> None
admin_view.build_context_composition_overview(..., direct_profile: str, direct_total_budget_chars: int | None, ...) -> dict[str, Any]
```

Safe runtime stat names used by reply-speed observability include:

```text
reply_intent_dequeued
direct_reply_result
proactive_reply_result
model_call
prompt_rendered
ocr_direct_prompt_wait
ocr_fetch_result
ocr_provider_result
ocr_route_result
send_group_msg_rate_limited
queue_event
```

### 3. Contracts

Environment keys:

| Key | Default | Contract |
|---|---:|---|
| `DIRECT_PROMPT_PROFILE` | `fast` | `fast`, `rich`, or `auto`; invalid values normalize to `rich` in prompt-service helpers |
| `DIRECT_PROMPT_TOTAL_BUDGET_CHARS` | `6500` | Hard total rendered direct prompt budget; non-critical optional sections may shrink to zero, but critical current-message content is preserved |
| `DIRECT_COALESCE_WINDOW_MS` | `0` | Optional same-sender direct burst coalescing window; `0` disables it and restores one-direct-intent-per-message behavior |
| `PERF_OBS_SAMPLE_RATE` | implementation default | Probabilistic sampling for safe detailed perf stats; never changes content-safety filtering |
| `OCR_DIRECT_PROMPT_WAIT_MS` | implementation default | Maximum wait before direct prompt construction proceeds without OCR or takes the controlled image-required slow/notice path |

Runtime stats and metrics contracts:

- Metrics remain dependency-free in `qq_hermes_bridge/metrics.py` and names keep the
  `qq_hermes_` prefix.
- Allowed Prometheus labels remain low-cardinality: `route`, `result`, `type`,
  `status`, `component`, `error_type`, and optional `group_id` only when
  `PROMETHEUS_INCLUDE_GROUP_ID_LABEL=true`.
- Reply-speed histograms/counters may expose durations, chars, queue sizes,
  section counts, truncation booleans/counts, profile labels, coalesced counts,
  coalescing window milliseconds, HTTP transport phase (`http_primary` or
  `http_fallback`), and safe status enums.
- `prompt_rendered` and admin prompt composition expose only metadata:
  prompt kind/profile, total budget, total char count, section keys/titles,
  section source/priority, section budget chars, rendered/original char counts,
  and truncation flags. They must not include section bodies.
- Generic field names that may carry content, such as `profile`, are unsafe in
  runtime stats. Use explicit safe names such as `prompt_profile` for prompt
  configuration metadata.
- Admin state may mirror the active direct prompt profile and total budget, but
  only as metadata in `prompt_composition` / compatibility `context_composition`.
- Direct burst coalescing may merge only not-yet-started direct intents from the
  same group, same sender, and same safe direct route. It must not merge
  proactive, commands, different senders/routes, reply-target, media/OCR-dependent,
  or already-started intents. Merged text may enter only the prompt path;
  runtime stats and metrics expose only counts, queue sizes, window milliseconds,
  statuses, and other low-cardinality metadata.
- Proactive prompt rendering must still contain `<SILENT>` exactly once.

### 4. Validation & Error Matrix

| Condition | Expected behavior |
|---|---|
| `DIRECT_PROMPT_PROFILE=unknown` | Prompt-service normalization returns `rich`; no exception in hot path |
| `DIRECT_PROMPT_PROFILE=auto` and short/simple direct text | Fast profile may be selected |
| `DIRECT_PROMPT_PROFILE=auto` and long/complex direct text | Rich profile may be selected |
| Total direct prompt budget is very tight | Non-critical optional sections shrink or drop; current message remains present |
| Fast profile renders direct prompt | Mentioned/related profile sections and self-learning safety rules remain available within smaller budgets |
| Runtime stat contains generic `profile` | Sanitizer drops it |
| Runtime stat contains `prompt_profile`, prompt budget, prompt chars, truncation fields | Sanitizer keeps these safe metadata fields |
| Metrics observation receives unsafe labels/values, URLs, secrets, or high-cardinality fields | Label filtering/sanitization omits or normalizes them; message processing continues |
| `PROMETHEUS_INCLUDE_GROUP_ID_LABEL=false` | No metric line contains `group_id` |
| Participation Shadow disabled or allowlist empty | No context inspection and no A4/A5 observation |
| Participation Shadow decision/clock/metrics callback fails | Increment only a fixed error counter; original production proactive object continues unchanged |
| Role-action Shadow receives wrong arm or A5 silence | No observation; increment only a fixed error counter |
| Role-action aggregate/admin summary throws | Return the full fixed content-free empty schema with a fixed error; `/admin/state` remains available |
| `DIRECT_COALESCE_WINDOW_MS=0` | Direct intents stay separate and queue behavior is legacy-compatible |
| Safe same-sender direct text arrives within `DIRECT_COALESCE_WINDOW_MS` | Pending tail direct intent may merge; prompt sees ordered merged text and reply targets the latest message |
| Direct coalescing sees reply/media/OCR/command/proactive/different sender or route | Do not merge; process as separate intent or route |
| OCR misses `OCR_DIRECT_PROMPT_WAIT_MS` | Direct prompt path records a safe timeout/wait status and proceeds without logging OCR text or image URL |
| Proactive is cancelled, stale, direct-pending, or revalidated low | Metrics use bounded skip statuses such as `direct_pending`, `stale`, or `skipped` |
| OneBot send fails | Metrics/logs expose only safe status code/status enum or exception type; no response body dump |

### 5. Good/Base/Bad Cases

- Good: `emit_perf_stat("prompt_rendered", kind="direct", prompt_profile="fast", char_count=3200, truncated_count=2, total_budget_chars=6500)` maps to prompt size/truncation metrics without prompt text.
- Good: `/admin/state` shows direct prompt section metadata and `direct_profile="fast"`, but serialized JSON has no `body`, raw section text, chat snippets, or prompt.
- Good: `ocr_direct_prompt_wait` records `status="timeout"`, `wait_ms`, and
  `timeout_ms` when OCR misses the direct deadline.
- Good: `queue_event` for a direct burst coalescing hit records
  `coalesced=true`, `kind="direct"`, `merged_count`, `coalesced_count`, queue
  sizes, and `coalesce_window_ms`, but no merged message text.
- Base: `PROMETHEUS_INCLUDE_GROUP_ID_LABEL=true` may include safe numeric group IDs;
  default output omits them.
- Bad: Exporting `profile` with a user's raw profile text, prompt section bodies,
  OCR text, image URLs, provider base URLs, API env var names, or user IDs as labels
  or admin JSON.

### 6. Tests Required

- `tests/test_prompt_service_module.py` must assert:
  - fast/rich/auto profile normalization and selection;
  - total prompt budget enforcement, including very tight budgets;
  - fast direct prompts preserve current message, profile lookup sections, output
    contract, and self-learning safety rules;
  - proactive rendered prompt contains `<SILENT>` exactly once.
- `tests/test_runtime_stats_module.py` must assert generic `profile` is dropped while
  explicit safe prompt metadata such as `prompt_profile`, budget, chars, and
  truncation fields survives.
- `tests/test_metrics_module.py` must assert new reply-speed metrics/histograms,
  direct coalescing queue-event metrics, and label safety, including default
  omission of `group_id`.
- `tests/test_admin_routes.py` must assert admin prompt composition exposes active
  direct profile/total budget as metadata only and contains no prompt/message text.
- `tests/test_reply_queue_module.py` must assert safe direct coalescing and no
  coalescing across proactive, command, reply-target, media/OCR, different
  sender/route, started-item, or window-expired boundaries.
- `tests/test_direct_reply_inflight.py`, `tests/test_proactive_speaking.py`, and
  `tests/test_bridge_ocr.py` must cover direct-over-proactive behavior, runtime
  direct coalescing integration, and OCR direct wait deadlines.
- Runtime validation:
  ```bash
  ./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
  ./venv/bin/python -m pytest tests/test_metrics_module.py tests/test_runtime_stats_module.py tests/test_prompt_service_module.py tests/test_admin_routes.py tests/test_direct_reply_inflight.py tests/test_proactive_speaking.py tests/test_bridge_ocr.py -q
  ```

### 7. Wrong vs Correct

#### Wrong

```python
emit_perf_stat(
    "prompt_rendered",
    group_id=group_id,
    profile=raw_sender_profile,
    prompt=rendered_prompt.text,
    image_url=image_url,
    provider_url=PRIMARY_MODEL_BASE_URL,
)
```

#### Correct

```python
emit_perf_stat(
    "prompt_rendered",
    group_id=group_id,
    kind="direct",
    prompt_profile=rendered.profile,
    char_count=rendered.char_count,
    total_budget_chars=rendered.total_budget_chars,
    truncated_count=sum(1 for section in rendered.sections if section.truncated),
)
```

---

## Scenario: Content-safe dialogue turn attribution trace

### 1. Scope / Trigger

- Trigger: Adding or changing the typed direct/proactive turn-stage trace, its
  runtime integration, deterministic replay signature, or the
  `dialogue_turn_trace` runtime-stat sanitizer.
- Why: Later dialogue refactors need stage-level attribution without retaining
  message content or changing production behavior. A per-stage log stream, loose
  dictionaries, or permissive coercion would create privacy, cardinality and
  exception-semantics risks.

### 2. Signatures

```python
dialogue_turn_trace.TurnStageObservation.normalized(
    stage: object,
    status: object,
    duration_ms: object = 0,
) -> TurnStageObservation

dialogue_turn_trace.finalize_turn_trace(
    *,
    interaction_id: object,
    validate_interaction_id: Callable[[object], str | None],
    route: object,
    observations: Iterable[TurnStageObservation],
    outcome: object,
) -> FinalizedTurnTrace

dialogue_turn_trace.observe_finalized_trace(
    trace: FinalizedTurnTrace,
    observer: Callable[[Mapping[str, object]], object],
) -> bool

runtime_stats.validated_interaction_hash(value: Any) -> str | None

emit_dialogue_turn_trace(
    *,
    interaction_id: object,
    route: object,
    perf: dict[str, Any],
    outcome: object,
    outcome_status: object,
) -> bool
```

### 3. Contracts

- `dialogue_turn_trace.py` is the sole typed/canonical trace owner;
  `runtime_stats.py` remains the sole interaction-hash validation and persistent
  sanitizer owner; `runtime.py` only maps existing lifecycle state and timings.
- Schema version 1 has the fixed order `queue`, `context`, `retrieval`, `planning`,
  `generation`, `validation`, `send`, `outcome`. Missing stages canonicalize to
  `not_reached` with zero duration.
- Persist exactly one flat `dialogue_turn_trace` record per completed direct or
  proactive turn. An escaping retrieval/generation/send owner exception may emit
  one failed record immediately before the same exception object is re-raised;
  the ordinary result recorder must not run afterwards.
- Safe persistent fields are exactly `schema_version`, `interaction_id`, `route`,
  `outcome`, `failed_stage`, `stage_count`, `replay_signature`, plus one fixed
  `<stage>_status` and `<stage>_duration_ms` pair for each stage. No arbitrary
  field is accepted.
- `interaction_id` is an exact built-in string matching the existing lowercase
  20-hex contract. `replay_signature` is an exact built-in lowercase 64-hex SHA-256
  of the canonical content-free trace. Do not create a second hash validator.
- Routes are `direct|proactive|unknown`; statuses are
  `not_reached|ok|skipped|suppressed|failed|unknown`; outcomes are
  `replied|failure_notice|suppressed|failed|silent|unknown`.
- `failed_stage` is the first canonical stage whose status is `suppressed` or
  `failed`; otherwise it is `none`. Stage count is bounded to `0..8`; every
  duration is finite and bounded to `0..3_600_000` milliseconds.
- Trace enum/numeric sanitization accepts exact built-in types only. It must not
  call hostile subclass or arbitrary-object `str`, `bool` or `float` methods.
  Unknown values normalize to fixed fallbacks or zero.
- The trace contains no raw chat, prompt, OCR/search evidence, output, exception
  text, group/user/message identity, model/provider identity, URL, path or
  arbitrary label. Prometheus ignores this event in Phase 0; do not add
  interaction-level labels.
- Trace construction, validation, sanitization and observer failures are fail-open
  and return/drop locally. They must not change queue policy, context, provider
  calls, prompt bytes, generation count, visible reply, send call, return value or
  existing owner-exception semantics.

### 4. Validation & Error Matrix

| Condition | Expected behavior |
|---|---|
| Interaction hash is absent, malformed, a string subclass, or validator raises | Finalization raises only `ValueError("invalid_trace")` with no chained private exception; runtime observer drops it |
| Route/outcome/status is unknown, too long, subclassed, or hostile | Normalize to the fixed `unknown` enum without invoking user coercion |
| Duration/count is boolean, string, nonfinite, hostile, negative or too large | Persist zero or the fixed upper bound according to the exact numeric contract |
| Observation is duplicated, forged, wrong-type, or more than eight are supplied | Reject with fixed `invalid_trace`; do not persist a partial record |
| Trace observer or runtime-stat sink raises | Return `False`; the production reply path continues unchanged |
| Retrieval/generation/send owner raises on an explicitly traced escaping path | Emit at most one content-free failed trace, then re-raise the identical exception object |
| Proactive search returns `ok` but required evidence is `insufficient` or `conflicting` | Mark retrieval `suppressed`; do not misattribute the skip to generation |

### 5. Good/Base/Bad Cases

- Good: A successful direct reply emits one ordered trace with retrieval `skipped`,
  generation/validation/send `ok`, outcome `replied`, and no content-bearing field.
- Good: A proactive send exception emits one failed trace whose first failed stage
  is `send`, then preserves the original exception and traceback semantics.
- Base: Runtime stats are disabled or trace validation fails; no trace persists,
  while the existing direct/proactive result, calls and outbound text remain equal.
- Bad: Emit one JSONL record per stage, include reason/exception/prompt/reply/IDs,
  accept arbitrary scalar coercion, mint another interaction hash, swallow an
  owner exception, or feed trace results back into routing.

### 6. Tests Required

- `tests/test_dialogue_turn_trace.py` must cover immutable canonical contracts,
  deterministic replay, repr/content privacy, duration bounds, exact hash and enum
  types, hostile validator/scalar behavior, exact sanitizer fields, fail-open
  observer behavior, and unchanged direct/proactive success calls and output.
- `tests/test_dialogue_turn_trace_bounds.py` must prove an unbounded observation
  iterable is stopped and rejected after the fixed prefix.
- `tests/test_dialogue_turn_trace_outcomes.py` must cover generation silence/failure,
  duplicate suppression, send failure, weak-evidence retrieval suppression, and
  retrieval/generation/send exceptions with one trace plus identical re-raise.
- Regression verification must include the existing runtime-stat, direct,
  proactive and OCR suites, Python compilation and `git diff --check`.

### 7. Wrong vs Correct

#### Wrong

```python
for stage, details in mutable_stage_dict.items():
    emit_perf_stat(
        "dialogue_stage",
        stage=stage,
        group_id=group_id,
        prompt=prompt,
        error=str(details.get("exception")),
    )
```

#### Correct

```python
trace = finalize_turn_trace(
    interaction_id=interaction_id,
    validate_interaction_id=runtime_stats.validated_interaction_hash,
    route=TurnRoute.DIRECT,
    observations=bounded_fixed_enum_observations,
    outcome=TurnOutcome.REPLIED,
)
observe_finalized_trace(
    trace,
    lambda fields: emit_perf_stat("dialogue_turn_trace", **dict(fields)),
)
```

---

## Scenario: Group-scoped reply isolation runtime state

### 1. Scope / Trigger

- Trigger: Adding/changing reply queues, reply workers, outbound send rate limiting,
  `/onebot` group routing, proactive/direct route helpers, OCR task scheduling/wait
  helpers, or tests that mutate runtime globals.
- Why: The bridge serves multiple allowlisted QQ groups from one runtime process. A
  slow send, full queue, missing/invalid `group_id`, blocked worker, proactive
  backlog, or OCR task in one group must not block or pollute another group.

### 2. Signatures

Runtime globals and helpers that participate in the group-shard contract:

```python
_reply_queue_by_group: dict[Any, deque[dict[str, Any]]]
_reply_locks_by_group: dict[int, asyncio.Lock]
_reply_workers_by_group: dict[int, asyncio.Task]
_send_locks_by_group: dict[int, asyncio.Lock]
_last_reply_at_by_group: dict[int, float]
_ocr_direct_tasks: set[asyncio.Task]
_ocr_context_tasks: set[asyncio.Task]
_ocr_direct_tasks_by_group: dict[int, set[asyncio.Task]]
_ocr_context_tasks_by_group: dict[int, set[asyncio.Task]]

def required_group_id_from_event(event: dict[str, Any]) -> int | None: ...
def group_id_from_event(event: dict[str, Any], default: int | None = TARGET_GROUP_ID) -> int | None: ...
def send_lock_for_group(group_id: int) -> asyncio.Lock: ...
async def send_group_msg_rate_limited(group_id: int, message: str, *, once: bool = False, duplicate_window: float = 30.0) -> tuple[dict[str, Any], bool]: ...
def select_command_action(event: dict[str, Any], user_text: str, group_id: int | None = None) -> dict[str, Any] | None: ...
def select_proactive_route_action(event: dict[str, Any], group_id: int | None = None) -> dict[str, Any]: ...
def select_direct_route_action(event: dict[str, Any], user_text: str, media_context: str = "", *, group_id: int | None = None, ...) -> dict[str, Any]: ...
def schedule_direct_ocr_for_event(event: dict[str, Any], *, base_text: str, identity: dict[str, str]) -> asyncio.Task | None: ...
def schedule_context_ocr_for_event(event: dict[str, Any], *, base_text: str, identity: dict[str, str]) -> None: ...
async def wait_ocr_direct_tasks(group_id: int | None = None) -> None: ...
async def wait_ocr_context_tasks(group_id: int | None = None) -> None: ...
```

Compatibility globals such as `_lock`, `_last_reply_at`, global OCR task sets, and
`group_id_from_event(..., default=TARGET_GROUP_ID)` may remain for legacy tests,
admin/default paths, and broad waits; new reply-side routing must use the
required/group-scoped helpers above.

### 3. Contracts

- A group is the unit of reply isolation. Direct/proactive queues, workers, reply
  locks, send locks, send cooldown timestamps, proactive state, and OCR wait sets
  must be keyed by `group_id` where they can block or mutate reply behavior.
- Same-group outbound sends remain serialized and rate-limited by
  `MIN_SECONDS_BETWEEN_REPLIES`; different groups must not share the send lock or
  last-reply timestamp.
- `/onebot` group-message reply routing must resolve `required_group_id_from_event()`
  before any reply side effects. Missing/invalid `group_id` returns
  `{"ok": True, "ignored": "missing_group_id"}` and must not remember messages,
  schedule OCR, score proactive, enqueue replies, start workers, or send.
- `group_id_from_event(..., default=TARGET_GROUP_ID)` remains acceptable only for
  admin/test/default/persona compatibility paths, not as the source of truth for
  reply routing side effects.
- Route selection helpers that accept `group_id` must pass that explicit group id
  into downstream scoring/enqueue code; do not let internal helpers recompute and
  fallback from the event.
- OCR scheduled tasks are tracked in both global sets and per-group sets. Done
  callbacks remove tasks from both registries and remove empty group entries.
- `wait_ocr_direct_tasks(group_id)` and `wait_ocr_context_tasks(group_id)` wait only
  that group's tasks. `group_id=None` preserves the existing global wait behavior.
- Runtime stats and metrics for this path may include low-cardinality statuses,
  counts, durations, and optional safe numeric `group_id`; they must not include raw
  chat text, prompts, OCR text, media URLs, provider URLs, tokens, or full provider
  responses.

### 4. Validation & Error Matrix

| Condition | Expected behavior |
|---|---|
| Group A is inside send cooldown | Group A waits; group B can send immediately if its own cooldown permits |
| Group A `send_group_msg()` is slow or blocked | Group B direct/proactive/command send is not blocked by group A's send lock |
| Group A direct queue is full | Group B direct enqueue still succeeds when B's direct queue has capacity |
| Group A direct worker/generation is slow | Group B direct worker can generate/send independently |
| Group A worker generation or send fails | Group B worker drains and sends normally |
| Group A has direct backlog | Group B proactive processing is not skipped as `direct_pending` |
| Group event has missing or invalid `group_id` | Return `ignored="missing_group_id"` before reply/OCR/proactive side effects |
| Group event is not allowlisted | Return the precheck ignore result and do not mutate allowlisted groups |
| Direct/context OCR task in group A is slow | `wait_ocr_*_tasks(group_b)` returns after B's tasks only; A remains pending |
| `wait_ocr_*_tasks(None)` is called | Wait all outstanding OCR tasks for backward-compatible global drain |

### 5. Good/Base/Bad Cases

- Good: `send_group_msg_rate_limited(202, msg)` uses
  `send_lock_for_group(202)` and `_last_reply_at_by_group[202]`.
- Good: `/onebot` computes `group_id = required_group_id_from_event(event)` once and
  passes it into command/proactive/direct route helper calls.
- Good: `select_proactive_route_action(event, group_id=202)` also calls
  `update_proactive_score(event, group_id=202)` so proactive state is keyed to
  the explicit route group.
- Good: `schedule_direct_ocr_for_event()` registers a task in `_ocr_direct_tasks` and
  `_ocr_direct_tasks_by_group[group_id]`, and the done callback cleans both.
- Base: Admin/test/default file lookup may still call `group_id_from_event(event)`
  with `TARGET_GROUP_ID` fallback when no reply side effects occur.
- Bad: A helper calls `group_id_from_event(event)` internally during reply routing
  and silently treats an invalid event as `TARGET_GROUP_ID`.
- Bad: `wait_ocr_direct_tasks(group_b)` gathers every global OCR task and waits on a
  slow image from group A.

### 6. Tests Required

- `tests/test_direct_reply_inflight.py` must assert same-group send serialization,
  cross-group send independence, slow group A direct worker not blocking group B,
  and group A worker generation/send failure not stopping group B drain.
- `tests/test_group_isolation_review.py` must assert missing/invalid `group_id` is
  ignored without reply/OCR/proactive side effects, non-allowlisted group events do
  not affect allowlisted direct replies, and explicit proactive route group id keys
  proactive state/enqueue correctly.
- `tests/test_reply_queue_module.py` must assert group A direct queue capacity/full
  condition does not affect group B enqueue/dequeue.
- `tests/test_proactive_speaking.py` must assert another group's direct backlog does
  not cause `direct_pending` for the current group's proactive intent.
- `tests/test_bridge_ocr.py` must assert direct and context OCR waits are
  group-filtered and global waits still drain all outstanding OCR tasks.
- Runtime validation:
  ```bash
  ./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
  ./venv/bin/python -m pytest tests/test_direct_reply_inflight.py tests/test_group_isolation_review.py tests/test_reply_queue_module.py tests/test_proactive_speaking.py tests/test_bridge_ocr.py tests/test_admin_routes.py -q
  ./venv/bin/python -m pytest tests -q
  ```

### 7. Wrong vs Correct

#### Wrong

```python
async def send_group_msg_rate_limited(group_id: int, message: str) -> tuple[dict[str, Any], bool]:
    async with _lock:
        wait = MIN_SECONDS_BETWEEN_REPLIES - (time.time() - _last_reply_at)
        if wait > 0:
            await asyncio.sleep(wait)
        data = await send_group_msg(group_id, message)
```

This serializes every group behind one process-wide lock/timestamp.

#### Correct

```python
async def send_group_msg_rate_limited(group_id: int, message: str) -> tuple[dict[str, Any], bool]:
    async with send_lock_for_group(group_id):
        last_reply_at = _last_reply_at_by_group.get(group_id, 0.0)
        wait = MIN_SECONDS_BETWEEN_REPLIES - (time.time() - last_reply_at)
        if wait > 0:
            await asyncio.sleep(wait)
        data = await send_group_msg(group_id, message)
        if send_group_msg_succeeded(data):
            _last_reply_at_by_group[group_id] = time.time()
```

#### Wrong

```python
async def wait_ocr_direct_tasks(group_id: int | None = None) -> None:
    await asyncio.gather(*list(_ocr_direct_tasks), return_exceptions=True)
```

This ignores `group_id` and can block one group's test/admin wait on another group's
slow OCR task.

#### Correct

```python
async def wait_ocr_direct_tasks(group_id: int | None = None) -> None:
    tasks = list(_ocr_direct_tasks if group_id is None else _ocr_direct_tasks_by_group.get(group_id) or ())
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)
```

---

## Safe Fields to Log/Export

- Counts, durations, statuses, route decisions, queue sizes, and component names.
- Search release/cutover reports may contain only fixed stage/status/error names,
  booleans, bounded counts, tool/schema versions, and complete validated Git
  revisions. Dirty/clean state must be reported honestly.
- Hashes only where explicitly designed for JSONL runtime stats; never expose
  hashes through Prometheus labels.
- Safe exception type names, not raw exception messages when they may contain
  provider responses or URLs.

---

## What NOT to Log

Never log or export:

- Chat message text, prompts, model replies, search queries, OCR text.
- Search plans, fetched-page URLs/text/excerpts, evidence assessments containing
  content, targeted follow-up queries, or provider response bodies.
- QQ passwords, QR codes, cookies, tokens, API keys, provider base URLs.
- Live or rollback `.env` contents, credential environment-variable names,
  systemd environment values, artifact file contents, local paths derived from
  identities, release command stdout/stderr, and runtime directory listings.
- Image URLs, full HTTP responses, stdout/stderr dumps in metrics.
- Unbounded IDs as Prometheus labels.

## Private dialogue-frame observability boundary

- `_conversation_frame`, `ConversationFrame`, `NormalizedEvent`,
  `ConversationTurn` and `ApplicationContext` are private in-memory migration
  values. Do not write them or their fields to ordinary logs, content-analysis
  logs, runtime-stat JSONL, metrics, admin responses, traces, hashes or outbound
  payloads.
- The only safe diagnostic view is `ConversationFrame.safe_summary()`, whose
  exact fields are fixed versions, route/media enums, recent/segment counts and
  targeting booleans. Phase 1 does not emit even that summary passively.
- Never add group/user/message identity, event time, content length, prompt/search
  projections, reply context, media context, recent-turn content or a content
  hash to frame telemetry. A construction failure is silently fail-open rather
  than logged with exception text.

## Dialogue planner Shadow observability

- The sole per-observation stat is `dialogue_planner_shadow`. Its safe fields
  are fixed route/status/planner enums, eligibility, four agreement booleans,
  projected fallback and bounded `duration_ms`.
- Do not persist plan anchors, reason codes, candidate count, group/user/message
  identity, names, text, hashes, model/provider fields or exception text.
- Planner latency remains a finite float rounded to three decimals and clamped
  to `0..60000`. Integer truncation is forbidden because it can turn a real
  `>5 ms` value into evidence that passes the `p95 <= 5 ms` gate.
- The cross-restart evaluator may consume the outer JSONL timestamp transiently
  to count UTC dates, but its result hides exact timestamps and input paths.
- Enum allowlists in `runtime_stats.py` must have a parity test against the
  typed planner owner plus the fixed `unknown` fallback.

## Prompt rollout telemetry

- Rollout observation is process-local and keyed only by fixed variant, stage,
  route, outcome, prompt-size, prompt-delta, latency, and compiler enums.
- Admin and offline reports may expose aggregate counts, renderer/generation
  names, configured enrollment counts, gate status, and rollback readiness.
- Never expose enrolled ID lists, selected-group enrollment, assignment digest or
  bucket, HMAC material, prompt/reply text, search evidence, URLs, exact latency,
  timestamps, provider/model identity, or exception text.
- Shadow compiler failure is a fixed aggregate failure reason. Candidate content
  is neither logged nor retained for diagnostics.
## Phase-20 direct local inclusion Shadow observability

- The sole lifecycle stat is `ocr_direct_local_inclusion_shadow`. Its fixed
  fields are `stage`, `status`, `inclusion_source`, `control_captured`,
  `projected_captured`, `duration_ms`, `additional_wait_ms`, and `error_stage`.
- Fixed stages are `candidate|prompt_outcome|late_completion|error`; fixed
  sources are `local|semantic_cache|none|unknown`; fixed owner errors are
  `candidate_owner|outcome_owner|late_owner|unknown`.
- JSONL may persist only the sanitized lifecycle plus framework `uptime_s` and
  outer timestamp. Runtime retains no content, identifier, task identity or
  candidate object. Exact timestamps are used transiently by the evaluator and
  omitted from aggregate output.
- Prometheus surfaces are
  `ocr_direct_local_inclusion_shadow_events_total`,
  `ocr_direct_local_inclusion_shadow_captures_total`,
  `ocr_direct_local_inclusion_shadow_duration_seconds`,
  `ocr_direct_local_inclusion_shadow_additional_wait_seconds`, and
  `ocr_direct_local_inclusion_shadow_errors_total`. Labels are fixed stage,
  status, inclusion source, `control|projected` type and owner-error stage only.
- Never emit chat/OCR text, media context/reference/hash/URL, group/user/message/
  interaction/task identity, prompt, provider/model/endpoint/credential,
  exception text, exact timestamp, PID or runtime-stat path.
- Admin exposes configured/active, control/projected/additional wait constants,
  current production wait and fixed privacy/no-effect booleans only. It does not
  expose per-event records or evaluator input/output.

## Functional review: direct lifecycle ownership (2026-10-23)

The public `process_direct_reply_intent` wrapper owns one request UUID and its
group-local inflight membership from entry through `finally`. Overlapping
requests in one group must not remove each other's membership. Send exceptions
use `record_direct_reply_runtime_result` before propagating; keep the unified
trace/result/aggregate contract without raw exception or message text. Request
identities are internal ownership keys, not new metric labels or log payloads.
`test_reply_lifecycle_observability.py` covers overlap, cancellation, failure and
terminal counts. Pending cleanup is request-specific, including send failure.

## Conversation-loop continuation measurements

Native parent/worker `model_call` records carry the existing minted interaction
hash so request attribution does not depend on neighboring timestamps. An
interrupted await records one `ok=false,error=interrupted` duration and propagates
cancellation; do not double-count completed calls. `answer_tool` retains only
the registered tool name (otherwise unknown), round, duration, returned boolean
and that hash, never tool arguments/results. Returned means an observation was
obtained, not that its claims or formula are correct. Worker/parent/tool spans
can overlap; do not sum nested spans as wall time. Reuse direct_reply_result's
queue and generation measurements rather than adding another queue owner.

The answer loop labels a deadline TimeoutError as timeout, not transport_error.
No retries, timeouts, concurrency limits or budgets change for this diagnosis.
`test_answer_latency_observability.py` covers two overlapping request joins,
tool/model privacy, interrupted-attempt accounting and cancellation propagation.

`answer_owner` records the route actually selected for each native request:
controller/legacy_understanding/native, fixed candidate stage, understanding and
intent booleans, and the existing interaction hash. Selection can be cancelled
before model I/O; it does not prove successful completion. The strict sanitizer
drops extra fields and unknown enums. Admin `active` flags describe the preferred
eligible path, not historical execution; controller eligibility can still fall
back when a rendered view does not fit. Expose eligibility/fallback-only and
`answer_flow` explicitly. Final consistency is active on release/continuity or
the eligible legacy intent+guard route, not merely because an old flag is enabled.
Native model-call records may include the numeric HTTP status (100..599), never
the provider error body. A 402 is an API rejection, not a semantic failure.

`test_answer_flow_status.py` covers selected controller, out-of-scope, actual view
budget fallback, native mode, legacy/admin compatibility, final-review stages,
safe owner fields and HTTP classification. Failure notices describe invalid
format/steps/source mismatch without claiming detected semantic misunderstanding;
recognize retired notices as failure echoes too.

Before-send suppression after rate waiting must still emit the existing
`send_group_msg_rate_limited` measurement. Suppressed results are not successful
platform sends: `ok=false`, with distinct `suppressed_before_send` and
`suppressed_duplicate` flags. Do not update send cooldown on cancellation.
Candidate final-release counters use only fixed result kinds (substantive,
unchecked, minimal acknowledgment, control drop/source change/output rejection).
They count release selection, not confirmed delivery or human correctness.
Plans and resolved source context remain request-local or in existing explicitly
enabled private traces; passive admin state exposes only the fixed stage enum.

## Public group status command (2026-11-03)

1. **Scope / trigger:** all admitted group messages may request `/stat` or `stat`
   without an @. Use the same whole-text, trimmed, case-insensitive matching as
   jrrp; embedded words, extra arguments and private messages do not trigger it.
2. **Signatures:** `stat_command.is_stat_command(text) -> bool`,
   `stat_command.render(snapshot, *, search_enabled, image_enabled, voice_enabled)
   -> str`, and `runtime.build_stat_command_reply(group_id, event) -> str`.
3. **Contracts:** reuse `admin_api_routes(group_id)`, `model_usage.route_observations`
   and `admin_view.build_api_status`. Display only safe model names, recent route
   status/last duration, fixed error categories or HTTP status and current-group
   search/image/voice switches. No endpoints, credentials, source labels, other
   group data or chat content. CQ-shaped dynamic labels are escaped. The approved
   card uses the heading `当前状态` and omits failover policy, uptime, queue counts
   and explanatory footer. Unavailable routes include a fixed Chinese explanation
   beside the HTTP code (e.g. `HTTP 503：服务暂不可用`), or a known timeout/transport/
   response-format reason. Unknown errors use `调用失败` or `请求失败`; never display
   arbitrary provider error bodies or infer a more specific cause from a code.
4. **Errors / availability:** configuration alone is not availability. Preserve
   disabled/not-configured/unknown/stale/unavailable states from the shared owner.
   Read the ledger outside the event loop through one `BoundedWork` slot with a
   two-second wait. Busy, timeout or read failure gives unknown availability while
   retaining configuration. Timed-out work keeps its slot until actual completion.
5. **Cases:** return one deterministic text message through the existing immediate
   command sender/rate guard, with no model, OCR/TTS, learning, compaction or
   conversational-memory insertion. Normal transport archives remain in effect.
   The command has no new group allowlist or private-message path.
6. **Tests:** `test_stat_command.py` covers exact matching, all-group event routing,
   private exclusion, per-group flags, no model/learning/OCR scheduling, safe
   rendering, no cross-group chat exposure, off-loop reads and failed-read fallback.
   Existing command, admission, model-usage/status and bounded-work tests apply.
7. **Wrong / correct:** dumping `/admin/state` or probing providers exposes too
   much or incurs costs. Project only the approved fields from existing recent
   observations; do not label unobserved models as healthy.
