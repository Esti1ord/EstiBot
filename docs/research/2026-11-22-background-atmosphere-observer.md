# Background atmosphere observer: design and first implementation

## Objective and scope

Maintain a current, group-local understanding of fast conversation and identify
natural opportunities for Esti to join it. The operator requested a simple,
efficient implementation, adjustable participation appetite, and deployment after
testing. This first stage runs on real traffic in **observation-only mode**:
it records opportunities, never enqueues or sends a reply. Direct replies and
ordinary proactive switches keep their current behavior. This is the agreed
checkpoint before enabling actual unsolicited speech.

The baseline is `cccc247`. Existing research results remain frozen. This new
stage measures the operational suitability of a continuously updated observer;
it does not claim a calibrated social-participation probability or a completed
human evaluation.

## Model choice and evidence

The unprefixed ShanghaiTech benchmark completed all 48 half-hour slots from
2026-11-19 to 2026-11-20, with 192 trials per model. Qwen3.8-Flash-Next-FP8
passed 95.8% of objective trials, with 97.9% request success and successful-call
P50/P95 of 2.62/8.61 seconds. DeepSeek-V4.1-Flash passed 97.9%, with 98.3%
success and 2.53/11.33 seconds. Qwen is the first observer candidate because
timeliness matters; DeepSeek is a possible later model-only comparison.

These are repeated invented attribution/arithmetic/retrieval/tool fixtures,
not diverse social judgment cases. No naturalness claim follows from them.
The observer uses the configured ShanghaiTech route, no paid fallback and no
automatic model change. Its calls have a separate billing purpose and do not
replace the last successful chat model in `/stat`.

## Minimal execution loop

1. After an admitted human message enters existing recent context, mark its
   group dirty. Keep one worker and one dirty bit per group, not a message queue.
2. Coalesce new messages on a fixed observation interval. Repeated messages do
   not postpone the timer indefinitely. With no new human message, stop working.
3. Wait for a global model slot; capture the latest context only after acquiring
   it. Defer new observations while that group is handling a direct reply.
4. Send the group's role, recent original messages and previous short note to
   one Qwen request. Reuse available image text; do not fetch images, search,
   invoke tools or maintain another historical-memory database.
5. Parse one small JSON result: `note`, `urge`, `anchor`, `point`. Replace the
   prior note, compare urge with the configured threshold, and record the result.
6. If messages arrived during the request, the next pass observes the newest
   state. A timeout or malformed result gets no immediate retry; the next new
   batch can recover. Failures never produce group messages.

The observer has no send callback or answer-queue access. This structural
separation makes observation-only behavior simple to test. A future sending
stage can pass the selected originals and point to the existing controller,
which retains the final participation/delivery choice and reads new arrivals.

## Meaning of the output

- `note`: a short revisable understanding of the current exchange, including
  participant relationships when relevant. No mandatory emotion taxonomy.
- `urge`: integer 0..100, how much this role wants to join **this exchange now**.
  It reflects social fit and an actual idea, not factual confidence, model
  capability, keyword importance or an estimate of human approval probability.
- `anchor`: one source reference from this exact window, or empty when silent.
- `point`: the proposed contribution, or empty when silent. It is a private
  content plan, not a generated QQ message or chain-of-thought explanation.

Zero means no wish to join; 100 means a very strong wish. The model is not shown
the configured threshold, so the same observations can be compared at different
thresholds without another provider call. A candidate requires a nonempty point,
an existing anchor and positive urge meeting the threshold. No second score,
random gate or compulsory factual-information benefit is added. Agreement,
emotion and joking may be valid contributions under the role.

Original messages remain evidence; the previous note is explicitly revisable.
Notes live only in memory, are cleared on recall/shutdown, and are not fed into
ordinary replies or long-term facts. After a long quiet interval, ignore the old
note. Successful own replies remain in the original context; pending reply
markers and bot-only activity do not trigger observation loops.

## Adjustable parameters

All settings use the `ATMOSPHERE_` prefix in `.env`; restart applies changes.

| Setting | Initial default | Purpose and trade-off |
| --- | --- | --- |
| `OBSERVER_ENABLED` | false in code; true on this authorized rollout | Starts background observation only. There is no live-send mode. |
| `MODEL` | Qwen3.8-Flash-Next-FP8 | Independent observer model selection. |
| `BASE_URL`, `API_KEY_ENV` | existing primary route if omitted | Reuse a configured channel; pin deployment to ShanghaiTech explicitly. No key value in reports. |
| `THRESHOLD` | 70 | Lower admits more candidate interruptions, higher admits fewer. This is the main behavioral control. |
| `THRESHOLDS_BY_GROUP` | empty JSON object | Optional per-group values for the same control; not separate feature permissions. |
| `INTERVAL_SECONDS` | 4 | Coalescing/observation cadence; smaller reacts faster but generates more calls. It is not a required silence period. |
| `TIMEOUT_SECONDS` | 15 | Bounds one observation; late requests stop without fallback. Based on measured latency, to be checked on real observer workloads. |
| `CONTEXT_MESSAGES` | 40 | Recent raw-message window; larger retains more exchanges but costs latency. |
| `CONCURRENCY` | 2 | Shared observer in-flight cap across groups; no per-message backlog. |

Keep 24000 source-text characters, 1024 output tokens and a 10-minute note
expiry as implementation constants initially. Do not expose temperature,
separate joking/helpfulness/emotion weights, mandatory minimum participation,
per-topic thresholds or retry counts without evidence they solve a problem.

Initial threshold 70 is an operator starting point, not a calibrated cutoff.
Compare 50/70/85 on the same records to understand sensitivity. Changing it
must not change the model prompt or candidate content. A frequency cap and
candidate freshness deadline belong to the future sending stage; reuse the
existing sending controls there. Do not treat recorded shadow candidates as
actual messages or impose a fictitious cooldown after them.

## Integration, retention and boundaries

Reuse recent context, group role loading, `native_chat.complete`, existing
private reply traces and the usage ledger. Keep passive admin output to config
and counters; source text, notes and opportunities belong only in opt-in local
traces. Existing trace rotation/15-day retention and recall deletion apply.
Group isolation, sender blocks, source revocation and secret redaction remain.
No raw data is written in this design record. Every group has the same feature;
an optional group threshold only adjusts participation appetite.

Only current context is sent to the already-configured provider. No additional
raw-image upload, external search or cross-group transfer is introduced. Group
access and moderation are checked again when forming/accepting a snapshot.

## Validation and release gate

Test burst coalescing, continuous-chat progress, no calls during silence,
latest-context capture after waiting, per-group isolation, concurrency, no
fallback/retry, threshold monotonicity, unchanged prompts at different
thresholds, recall cancellation, shutdown and no actual sends. Exercise runtime
hook and trace integration with mocked I/O and invented messages.

An invented live smoke may check ShanghaiTech JSON compatibility. After an idle
restart, verify the service/heartbeat, observer counters and a real observation
when naturally available. Mechanical tests establish plumbing only. Human review
must separately judge attribution, social fit, timing and missed opportunities
before a later change enables actual unsolicited sending. Do not tune frozen
research fixtures or add scenario prompts to force a desired result.

Implementation, test results, commit and deployment observations are recorded
below as completed. Rollback: disable `ATMOSPHERE_OBSERVER_ENABLED` and restart;
there is no database migration or lasting change to main-model replies.

## Implementation and validation record

Implemented `qq_hermes_bridge/atmosphere_observer.py`, small runtime hooks,
dedicated usage-purpose classification and private trace/admin integration.
Added `scripts/report-atmosphere-observer.py` to compare thresholds on retained
observations without another model call or copying private content into reports:

```sh
venv/bin/python scripts/report-atmosphere-observer.py --thresholds 50 70 85
```

Optional `--group` limits that local report to one group. Detailed human review
uses the existing private reply trace's `atmosphere_observation` stage; normal
admin summaries never expose notes or original messages. Quote preview, author,
reply target and real platform mention metadata now survive recent-context
projection. They do not change ordinary message text or trigger admission.

Final focused validation: **160 passed in 15.31 seconds**:

```sh
LD_PRELOAD=/home/roxy/qq-hermes/deploy/sqlite/.runtime/libsqlite3.so.0 \
venv/bin/python -m pytest -q --tb=short \
  tests/test_atmosphere_observer.py tests/test_atmosphere_observer_runtime.py \
  tests/test_atmosphere_observer_report.py tests/test_model_usage.py \
  tests/test_reply_trace.py tests/test_conversation_controller_runtime.py \
  tests/test_group_moderation.py tests/test_conversation_view_runtime.py \
  tests/test_concise_controller_prompt.py tests/test_address_semantics.py \
  tests/test_admin_state_responsiveness.py
```

Compilation and `git diff --check` passed. No separate project lint/type-check
command was found. Three existing trace assertions were updated to locate the
repair instruction within the exact request, rather than assume it is the final
message after the preceding turn's transient-state simplification. Request
equality across fallback and trace/send checks remain intact.

One invented live Qwen observer call returned valid JSON in **1.500 seconds**,
with 51 output tokens. Usage logging was disabled for this smoke and no QQ call
was made. This proves API/schema compatibility for that case only. No live
appropriateness score or human review result is inferred from it.

## Deployment and availability checkpoint

Implementation commit: `eba0b63`. Deployed on 2026-11-22 after waiting for reply
and media workers to become idle. A private `.env` backup was created. The
observer's route was pinned to the existing ShanghaiTech endpoint/credential
reference, with Qwen, threshold 70, interval 4 seconds, timeout 15 seconds,
40 recent messages and concurrency 2. Existing ordinary proactive speech stays
disabled. No actual-sending mode was implemented or enabled.

Post-restart connection was confirmed online with a fresh heartbeat and zero
event errors. The fresh systemd invocation had zero ERROR, CRITICAL, Traceback
or unhandled-task-exception records. Natural incoming messages reached the
observer, but the first **six observations failed**, with no successful live
observation or candidate at the final check. Requests timed out or received
HTTP 500; these are provider/transport failures, not rejected JSON outputs.

To distinguish a payload issue from availability, a further invented 40-message
window with the existing base persona was tested: Qwen returned HTTP 500 after
13.907 seconds, and ShanghaiTech DeepSeek returned HTTP 500 after 14.175 seconds.
A minimal Qwen observation subsequently timed out too. All development probes
were no-send with usage persistence disabled. The earlier 1.500-second valid
Qwen result is retained; the later negative evidence is not replaced by it.

No model switch, paid fallback, wider deadline or automatic immediate retry was
introduced in response to these failures. The enabled observer awaits new
messages and can recover on a subsequent batch. Deployment and local mechanics
are verified; **successful real-traffic observation and human assessment remain
pending provider recovery**. Use the aggregate report and private trace stage
to check recovery before considering any actual unsolicited sending.
