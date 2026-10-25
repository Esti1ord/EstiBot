# Speech-intent proposals and offline fixtures

## Scope and interfaces

`speech_intent.SpeechIntent(targets, image_count=..., available=..., observations=...)`
owns one request-local content proposal. `submit(object) -> bool` validates shape
and source membership. `schema()` advertises `submit_speech_intent` and an 8000
character transport contract. It does not choose participation, delivery or truth.

## Contracts

- Anchors match the unchanged understanding owner (`current` only). Broader
  anchors require an independent change to the shared interpretation contract.
- `has_point` is a strict boolean. True requires a nonblank point (<=160), target
  and stance. False allows omitted/empty point and optional remaining fields.
- Evidence has at most 8 entries, exact kind plus ref (<=80); unresolved has at
  most 4 nonblank strings (<=240). Unknown/additional fields are rejected.
- Message handles normalize to existing message IDs. Image indices and tool
  observation IDs must belong to the same request's catalogs. No cross-group
  lookup, display-name resolution, source invention or semantic classifier.
- True answer/correct needs evidence or an unresolved item. Source presence does
  not establish factual correctness. Other stances need no factual source.
- Invalid revision retains the previous proposal; source revocation prevents
  accessors/result reuse and rejects submission with source_changed.
- Errors identify known field paths, never rejected values or arbitrary keys.
  Instances have content-free repr. Only explicit result() exposes proposal text
  to its caller; it must not be logged as a passive metric.

## Offline replay and annotation boundary

`speech_intent_replay.build_case` preserves each current author's fixture identity
and never reads expected gold into model-facing inputs. `FixtureTools` returns
only local fixture observations, and `replay(case, steps)` validates explicit
caller-supplied steps. No live provider mode, archive reads, image fetching,
network requests or QQ sends are permitted in this P1 harness. CLI stdout holds
aggregate structural counts only; no semantic/naturalness score.

The P0 corpus was replaced by user-supplied de-identified real cases and its labels
accepted by the user on 2026-10-24. This specific approval is not permission to
extract more history or send the corpus externally. Gold is for human review;
filled fields and structural passes alone do not establish accuracy. Human-flavor
ratings require an identified candidate reply. Keep known semantic concerns in
the research record rather than silently rewriting user-approved examples.

## Validation matrix

| Input/event | Result |
| --- | --- |
| Valid false proposal | Accepted without a delivery decision |
| True answer without evidence or unresolved | Reject with field-specific feedback |
| Foreign message/image/observation | Reject whole revision; retain prior proposal |
| Unknown property, wrong type, oversized field | Reject without echoing the value |
| available becomes false | No usable point/result; submission fails source_changed |
| Fictional replay with blocked tools | No external access, no observation ID minted |
| Filled human labels | Never injected into source rendering or auto-scored |

Tests: `test_speech_intent.py`, `test_speech_intent_replay.py`, and
`test_speech_intent_fixture.py`. Runtime integration and no-point delivery behavior
are separate phases, not implied by acceptance of a P1 proposal.

## P2 answer-loop integration

`answer_agent.run(..., speech_intent=None)` is disabled by default. When supplied,
its targets must match the shared snapshot. Understanding precedes intent even
if the caller omitted the standalone understanding state. Runtime enables this
through `SPEECH_INTENT_ENABLED=false`, requiring the existing agent/actions path.
Both owners use the same image directory and deletion epoch. Admin state reports
enabled/active separately, shared budgets and an aggregate no-point silence count.

- Pending intent exposes only submit_speech_intent. Alone/nontruncated/no-body
  submission is mandatory; controls, reads and prose are rejected until accepted.
- Ordinary false proposals return successful silence_no_point immediately, with
  no extra model request. Real platform @ requires speech only (user clarification
  2026-10-24); it does not prescribe topic, target, stance or answering the sender.
  False proposals get at most two repair opportunities within existing budgets;
  exhaustion follows the existing failure reply path, never no-point silence.
- Accepted point feedback stays in tool data, never system authority. Context
  budget includes feedback. New reads invalidate understanding and intent, using
  the same o identifier; understanding revisions also invalidate the intent.
  Drafts from a superseded point cannot be used as truncated fallback.
- Source revocation before/after model or tool await suppresses content and
  delivery. Runtime must suppress the failure reply on source_changed too.
- The stage shares existing deadlines, rounds, the single existing wrap-up slot,
  token/context limits and retrieval budget. Empty repair and wrap-up cannot
  bypass a pending stage. Disabled prompts, schemas and behavior remain unchanged.
- New passive events contain fixed stage/count/boolean/stance fields only. Point
  text is local model state; existing explicitly enabled sensitive traces are a
  separate facility, not a new passive proposal log.

Protocol tests use mocked model turns and local corpus rendering. They establish
ordering/delivery behavior, not semantic correctness, human flavor or API latency.
No corpus is sent to a provider by these tests. P3 trigger expansion and P6 group
scope/human review are separate gates.


## P3 content-driven opportunity contract

### Scope / trigger

The user explicitly authorized ordinary-message participation without an
invitation prerequisite (2026-10-24). This applies only to gate-admitted native
speech-intent requests; disabled legacy participation remains unchanged.

### Signatures

- speech_gate.opportunity_gate(group_id, event, *, engage_by_group, default_p)
- speech_gate.send_gate(group_id, event, *, send_by_group, default_p, obligation)
- answer_agent.run(..., opportunity=False)
- handlers.direct_action_for_event(..., speech_opportunity=False)
- send_group_msg_rate_limited(..., before_send: Callable[[], str] | None = None)

### Contracts

SPEECH_GATE_ENABLED defaults false; effective activation also requires intent,
native agent and reply actions. Engage/send defaults are 0.2/0.5; group maps reuse
the existing parser. Invalid probabilities fall back, never clamp to admission.
The v1 SHA-256 seed uses group, normalized numeric message ID, event-time minute
bucket (missing time = zero), and gate kind. It ignores content and process hash
randomization. GateDecision contains enter/p/seed/kind only. P3 wires opportunity
only; send_gate remains pure until P4.

Only the route mints _speech_opportunity in queue intent; ignore inbound markers.
Use distinct speech_opportunity trigger to prevent coalescing into at/name work.
Actual @ bypasses opportunity; private/self messages cannot start optional work.
Opportunity Understanding retains truthful addressed_to. Replace the compiler's
embedded invitation policy in a copied session; do not merely append conflicting
instructions. Complete understanding and intent before optional body/controls.

before_send runs after rate waiting and before QQ under the group lock. Empty
string permits sending; fixed reason returns suppressed_reason without send,
cooldown or history updates. Optional requests use it to recheck switches and
source epoch even on quote fallback. A failed optional answer stays silent.

### Validation / error matrix

- Invalid gate metadata: fixed ValueError; runtime optional route stays silent.
- Missing target/intent for opportunity: speech_opportunity_prerequisite.
- Switch rollback after enqueue: no legacy fallback; cancel optional work.
- Source revocation during generation or rate waiting: no optional send.
- False point: immediate silence; real @ follows P2 bounded repair instead.

### Good / base / bad cases

Good: ordinary group-addressed message produces a point, then optional speech.
Base: gate off retains invitation-based legacy behavior and real-@ obligation.
Bad: rewrite addressed_to=bot to manufacture permission for an ordinary message.

### Required tests

Gate vectors/cross-process determinism, 0/1 and invalid probabilities, mode-off
and missing dependencies, real-at exemption, truthful group addressing, optional
skip/no-point, compiled policy replacement, private/self/forged-marker rejection,
rollback at queue/model/send-wait, source revocation, and sanitized audit fields.
Full suite must add no failures beyond the exact frozen research inventory.

### Wrong versus correct

Wrong: send winners through the old proactive path, where invitation rules still
reject them; or change global addressed_to_me semantics.
Correct: use the authorized queue-owned opportunity mode in the existing P2 loop,
leaving old controls and disabled-mode prompts unchanged.

## P4 send lottery boundary

- Scope: accepted optional intent replies only; no new generation variable.
- Interface: compose speech_gate.send_gate with the existing before_send callback
  inside send_group_msg_rate_limited, after the group rate wait and before QQ.
- Contract: cache one decision per request across rejected-quote fallback. Real
  platform @ has p=1/empty seed and performs no draw. Required failure notices
  bypass the lottery. SPEECH_GATE_ENABLED=false performs no lottery call.
- Validation: missing/invalid optional event metadata suppresses with a fixed
  reason. A normal miss is ok=True/replied=False/ignored=speech_gate_send, not
  an error or duplicate. Its turn trace is SILENT/OK with send stage skipped.
- Good/base/bad: miss preserves successful-send timestamps; off preserves old
  sends; retrying a miss or redrawing after quote rejection is forbidden.
- Tests: rate-before-draw, p=0/1, group override, @ exemption/failure notice,
  callback-off parity, one audit across quote fallback, no history/cache/cooldown
  on a miss, and successful-silence trace classification.
- Wrong: draw before the limiter or use duplicate suppression to represent a
  missed lottery. Correct: decide under the existing lock after waiting and
  return the explicit silent reason before any send side effect.

## P5 passive feedback contract

### Scope and signatures

REACTION_EVENT_PROBE_ENABLED=false gates passive observations only.
onebot.reaction_counts(event) -> tuple[(numeric_emoji_id, reported_total), ...].
speech_feedback.Probe owns sent/reaction/inbound/review/clear operations.
GET /admin/speech-feedback requires the existing local admin authorization,
selected group and limit=1..200. /admin/state reports enabled/status/counts.

### Contracts

The parser supports NapCat group_msg_emoji_like with at most 32 likes entries.
Counts replace previous per-emoji totals; zero removes. Never sum repeat snapshots
as new votes or call non-like emojis disapproval. Bind to locally registered,
successfully sent bot IDs in the same group. Native optional misses and failed or
unidentifiable sends are not feedback targets. Real-@ and command records are
not spontaneous samples. Only the final validated stance enum is propagated.

Short words use the fixed exact map, explicit quote or first following message,
and 300-second window. They never become model prompts, preferences or decision
inputs. Registry bounds are 200 records/200 notices, displayed retention 24h;
process-local storage resets on restart. Cross-thread reports share a small lock,
perform no IO and do not mutate the registry. Any recall clears the current
group's observations; no cross-group clear. Report only group_hash/time/stance/
fixed counts, never reply keys or content. Passive observer failures cannot
change sending. Disabled probes collect nothing and expose no retained rows.

### Validation and error matrix

Unknown/malformed notice -> no observation; valid unmatched notice -> unmatched;
no observed notices -> no_events (reaction 无事件), without guessing a cause.
Out-of-range admin limit -> 400; unauthorized request -> 403. Missing send ID or
failed send -> no registration. Unknown stance -> unknown, never inferred from
text. Duplicate inbound messages remain filtered by the existing event owner.

### Good / base / bad

Good: repeated count=2 remains 2; recall clears same-group observations.
Base: disabled probe preserves identical model requests and outbound content.
Bad: count every repeated notice as another vote or treat counts as human gold.

### Required tests and wrong-versus-correct

Parser boundaries, isolation, snapshot replacement/removal, temporal association,
expiry/capacity, recall, auth/limits, content safety, off/on request/send parity,
observer faults and failed/unidentified sends. Use invented events, no live API.
Wrong: retain point/body for easier review or inject feedback words into prompts.
Correct: keep bounded metadata and let humans review locally; P6 separately owns
activation scope, actual NapCat observations and human acceptance thresholds.

## P6 preparation: experiment scope

- Scope/signature: speech_scope_permits(group_id), speech_intent_active(event),
  speech_gate_active(event) and speech_probe_active(group_id) share optional
  SPEECH_EXPERIMENT_GROUP_IDS. This selects the new experiment, not data access.
- Contract: reuse analysis_log_utils.parse_group_ids. Blank -> None/earlier global
  switch behavior; nonempty invalid list -> empty set/no selected groups. Native
  agent/actions and public feature switches remain required and unchanged.
- Apply selection to intent construction, its automatic understanding, opportunity
  admission, pre-send revalidation, probe collection and reports. The standalone
  understanding switch is preserved. Admin exposes scope count/effective state,
  not the raw group list. Shared pytest explicitly uses blank scope.
- Matrix: selected + enabled + prerequisites -> experiment; outside scope -> old
  behavior; queued optional group removed -> cancel; invalid nonempty scope -> no
  experiment; real @ outside scope -> old required reply, no new intent stage.
- Good/base/bad: explicit test scope preserves others; blank retains old switch
  contracts; assigning p=0 to all other groups is not baseline preservation.
- Tests: config normalization, scope-specific native stage construction, outside
  ordinary routing, unchanged standalone understanding, no implicit prerequisite
  enabling, probe isolation, admin fields and removal during send waiting.
- Wrong: globally enable native prerequisites or clear scope as a rollback while
  feature switches stay on. Correct: retain explicit scope, close the public
  feature switches for rollback, and require selected-group readiness before live
  activation. User group/criteria and actual human review remain mandatory P6 gates.

## P6 approved live review (2026-10-24)

The user approved one privately configured test group and the frozen criteria in
the P6 task's research/p6-live-human-review.md: point correctness >=90%, reasonable
model silence >=85%, spontaneous misparticipation <=10%, real-@ missed speech 0%,
mean human naturalness >=3.5/5. Minimum review is 100 distinct decisions across
at least three days (50 spontaneous sends, 30 model silences, 20 real @ cases).
Lottery misses are controls only. Empty human labels are not success, and model
self-assessment/probe totals cannot substitute for review. Keep activation and
human acceptance distinct; the probe's 24-hour process-local retention requires
daily review records for the multi-day gate. Private identifiers, raw content and
local configuration backups stay outside version control.

## P6 name-candidate revision (2026-10-24)

### Scope and signatures

The user requested name-triggered interpretation before continuing long human
review. Within the active experiment only, configured name/alias matching admits
the native understanding stage before engage lottery. The queue-owned trigger
is speech_name_mention, carrying _speech_opportunity and _speech_name_mention.
answer_agent.run(..., name_mention_gate: Callable[[bool], bool] | None = None)
calls the callback after each valid understanding submission. It requires the
existing opportunity/intent prerequisites and cannot be combined with real @.
Understanding.result(content_driven=False) retains exact legacy feedback by
default; content-driven feedback cannot reinstate the invitation prerequisite.

### Contracts

The boolean callback input is the existing model-understood addressed_to_bot,
not lexical detection or a manufactured addressed_to_me. Bot-addressed candidates
continue without engage draw; incidental/unknown addressing draws the ordinary
gate once and caches it across revisions. A miss is successful silence with
ignored=speech_gate_opportunity, distinct from direct_model_silent in traces.
Intent/no-point and skip_reply retain authority to choose silence even when
addressed to the bot. Names do not create mandatory speech or failure notices.

Only a successful substantive reply's final available understanding determines
the local _speech_name_addressed result. That result plus the queue-owned name
mode exempts the send lottery; it does not bypass scope/epoch/rate-limit checks.
Quote fallback reuses the same send decision. Addressed-name replies are not
spontaneous probe samples. Other groups, real @ and disabled behavior remain
unchanged; inherited name matching never becomes a semantic keyword classifier.

### Validation and error matrix

| Condition | Result |
| --- | --- |
| Named, model addresses bot, chooses speech | No engage/send draw |
| Named, model addresses bot, no point or skip | Model-chosen silence |
| Named, incidental or unknown, engage miss | Lottery control, no intent/body |
| Named, incidental, engage pass | Existing optional intent/send path |
| Understanding revised away from bot | Re-evaluate admission; no stale send exemption |
| Switch/scope/source revoked | Cancel optional work, no failure notice |
| Inbound private mode fields | No authority to admit or exempt |

### Good/base/bad cases and required tests

Good: a direct name call can get an answer with both probabilities zero, while
a closing remark can remain silent. Base: real @ still requires speech, and
ordinary unnamed messages retain the original lotteries. Bad: make every name
mention obligatory, treat an incidental reference as bot addressing, or count
post-understanding lottery misses toward human voluntary-silence samples.

test_speech_name_mention.py exercises the real entry/queue/model/send chain,
revision caching/final send exemption, source/scope/switch revocation, truthful
probe classification, queue ownership and distinct @ triggers. Existing
opportunity/scope/send/understanding tests retain baseline contracts. Mechanical
checks do not establish real model classification quality.

### Wrong versus correct

Wrong: skip all lotteries merely because is_name_mention(event) is true.
Correct: use name matching to request interpretation, let the model decide
addressing and reply necessity, then derive exemption from final local state.

## Live regression checkpoint (2026-10-24)

P6 was rolled back after confirmed inappropriate spontaneous participation;
see research/p6-live-regression-rollback.md in the P6 task. Keep its negative
evidence and stopped cohort separate from any future repair. Valid has_point and
lottery wins do not establish timely, appropriate participation. The opportunity
path currently lacks mandatory explicit participation assessment independent of
invitation, cross-turn withdrawal enforcement and optional-candidate freshness
checks. These are recorded repair requirements, not already implemented contracts.
Do not infer permission to reactivate from passing mechanical tests alone.

## F1: explicit opportunity participation

### Scope / trigger

The post-incident repair plan requires a standalone model participation decision
after positive intent in opportunity mode, including name candidates. Activation
uses existing speech scope/intent/gate switches, all still off in deployment.
Real @ and non-opportunity behavior retain their earlier contracts.

### Signatures

answer_agent.run(..., opportunity=True, speech_intent=state) requires participation
even when the optional caller participation_required argument is false. No new
public parameter or reply_actions schema is introduced. The existing
choose_delivery({}) selects speech; skip_reply({}) selects silence.

### Contracts

Pending participation advertises only the two controls, with local descriptions
requiring one standalone, nontruncated call and no body/retrieval. Do not require
addressed_to_me=true or change its meaning to worth_speaking. Explicit claims of
bot addressing still cannot contradict Understanding. Ordinary group-addressed
speech remains allowed after choose_delivery({}). Positive intent alone cannot
authorize body output or a truncated fallback.

No-point intent stops immediately as before. Revised intent/understanding or
successful reads invalidate participation and require a new decision. A fresh
decision may select silence after previous speech selection; existing send-target
immutability otherwise stays in force. One existing participation repair and one
existing wrap-up slot remain shared with the original budgets; do not allocate
extra rounds to finish a newly selected delivery after wrap-up exhaustion.

Opportunity decision observations use action=speak/silence rather than falsely
marking addressed_to_me. Disabled and real-@ requests keep legacy observation and
prompt payloads. Withdrawal, freshness and semantic consistency remain F2-F4.

### Validation / error matrix

| Input | Outcome |
| --- | --- |
| Positive intent then standalone choose_delivery | Next round may generate body |
| Positive intent then standalone skip_reply | Successful silence |
| Plain/mixed/truncated participation attempt | No body or retrieval; bounded repair |
| Repeated missing decision or exhausted budget | No unapproved body; missing-decision failure |
| New point/read after prior decision | Re-enter participation stage |
| False point | Existing immediate silence_no_point |
| Real @ or disabled feature | No new participation stage |

### Good / base / bad cases

Good: group addressing remains truthful while a separate decision chooses speech.
Base: real @ still requires speech with unchanged model requests. Bad: use an
invitation boolean as participation value, accept a mixed decision/body request,
or generate an unapproved body merely because the budget is almost exhausted.

### Tests required

test_speech_intent_agent covers ordering, mixed tools/body/truncation, bounded
repairs/wrap-up, no-point, redecisions and empty-result repair. Opportunity/name
runtime tests include the added decision request before send; probe on/off still
produces identical requests and sends. Keep exact frozen-failure accounting in
the full suite and byte-identical unaffected-path comparison evidence.

### Wrong versus correct

Wrong: mark participation decided on intent acceptance and let plain body imply
permission. Correct: require the model's standalone existing control first,
without manufacturing an invitation or changing the actual-@ contract.

## F2: structured group withdrawal

### Scope and signatures

Active speech-intent sessions expose optional opt_out_minutes on the existing
controls through Targets.control_schemas(opt_out_enabled=True). The default is
false. reply_actions.split_opt_out validates and removes the extension before
the unchanged delivery parser. answer_agent.run(..., commit_opt_out=callback)
invokes the callback only after full control acceptance. No extra model round.

speech_exit_state.State.set(group_hash, minutes, now=..., since=...) stores an
expiry; active(group_hash, now=..., own_until=None) checks it; clear(group_hash,
now=...) removes it and prevents older in-flight requests from reinstating it.
Runtime owns the State instance, group hashing, time and all mutations.

### Contracts

- opt_out_minutes is a strict integer 1..60; omission does nothing. Null/bool/
  fraction/string/out-of-range values fail control validation. The suggested
  10-minute suggestion was selected under the user's delegated decision authority
  on 2026-10-25; it is never an absent-field parser default.
- A model decides withdrawal through controls. Text, keywords, names and passive
  observations cannot set/clear state. No new probability or semantic veto.
- Ordinary/name candidates check at entry, dequeue and the existing before_send
  boundary after waiting/drawing. A name addressed to the bot is still optional.
  Suppression returns ok=True/replied=False/ignored=speech_opt_out, emits a
  successful SILENT trace at send, and leaves sent history/cooldown unchanged.
- The committing choose_delivery turn may send its current statement, subject
  to the original lottery. Only its own current expiry grants that exemption;
  another withdrawal revokes it, including on quote fallback. This boundary was
  retained under the user's delegated decision authority on 2026-10-25.
- Real outer @ clears at arrival and dequeue, is always exempt at send, and may
  commit a new withdrawal while speaking. Self/@all/other-user/text mentions
  cannot resume. A recall purges the affected group's state and source epoch.
- The owner retains only group hashes and expiry/last-clear timestamps. Restart
  clears all state. Logs use fixed speech_opt_out_set/skip plus group_hash/count.
  Feature-off schemas, prompts and normal legacy send behavior stay unchanged.

### Validation matrix and required tests

| Input/event | Result |
| --- | --- |
| Valid skip_reply with opt_out_minutes | Commit; silent now and block later candidates |
| Valid choose_delivery with opt_out_minutes | Commit; current statement eligible; later candidates blocked |
| Invalid target, extra field, mixed/truncated control | No withdrawal mutation |
| Missing field or disabled feature | No new state or disabled schema/prompt change |
| Active state from another group | No effect |
| Expiry / actual @ | Resume only the relevant group |
| New state while rate waiting / quote retry | Recheck before QQ; successful silence |
| Older in-flight commit after actual @ | Ignore stale commit |

test_speech_exit_state covers parsing, immediate submission, entry/dequeue/send,
expiry/isolation/restart, @ priority, source recall, disabled compatibility and
real log sanitizers. Existing opportunity/name/intent/required-@ tests retain
their semantics. Full regression must add no unexpected frozen-study failures.

### Good, base, bad and correction

Good: skip_reply({"opt_out_minutes":10}) enforces a group-local exit. Base:
skip_reply({}) remains one-turn silence. Bad: infer withdrawal from body words,
let a name wake-up bypass state, or only check before a rate wait. Correct:
validate the structured control once and enforce its state at the existing
runtime boundaries without overriding the real-@ obligation.

## F3: send-time freshness

Scope: active optional opportunity/name sends, including addressed name replies.
Real platform @ is exempt. Positive finite SPEECH_SEND_MAX_QUEUE_SECONDS and
SPEECH_SEND_MAX_ANCHOR_SECONDS default to 30; invalid configuration uses 30.

speech_gate.stale_reason uses monotonic enqueue-to-send age and wall-clock anchor
age separately. Current anchor presence comes from the live group window, not
the frozen prompt snapshot. Missing queue time -> queue_age; absent/recalled/
evicted/undated anchor -> anchor_stale. Exact threshold is allowed; greater age
expires. Never replace absent timing with now or skip the check for a name.

Run under before_send after rate waiting and the lottery, rechecking on quote
fallback. Keep other source-epoch checks before sending. Drops are successful
speech_stale_drop silence, with no send timestamp/cooldown/bot-history mutation.
Logs use fixed reason/group_hash/count and separate per-reason counters; admin
shows effective limits. Feature-off legacy behavior and real-@ obligation stay.

Good: a 31-second queued optional response is silently discarded. Base: a fresh
candidate proceeds through existing gates. Bad: use wall time for monotonic
queue age, or consult only the old snapshot. Correct: compare each clock with
its owner and read current-window membership under the send lock.

Required tests: test_speech_send_gate and test_speech_gate_config cover invalid
settings, exact boundaries, queue/anchor expiry, missing metadata, eviction and
recall, wait-before-check, quote fallback, @/disabled exemptions, safe counters
and successful-silence tracing. Integration helpers supply real-shaped enqueue
times and anchors; they must not bypass freshness to keep old mocks passing.

## F4: final-body consistency

Scope: CONSISTENCY_GUARD_ENABLED=false, effective only with scoped speech intent
and native prerequisites. `speech_consistency.review` receives read-only proposal
snapshots, visible evidence, final body, original remaining deadline/tokens and
callbacks for transport, source validity and output normalization. Returns a
content-private Result(text, status, checks, repairs, output_tokens).

Check after compression and cleanup; never edit a passed body. Fixed checker
instructions treat all embedded context as data, exclude hidden reasoning and
review only uncertainty, subject relations and factual grounding. Strict verdict
is exactly {consistent: bool, issues: [str]}, rejecting duplicate/extra keys,
truncation/tools, contradictory issues and bounds. One repair then one recheck.
No retrieval, semantic keyword rules, scores or naturalness-policy change.

Optional/name inconsistency or unavailable check => successful
speech_consistency_drop silence, without sent history/cooldown. Real @ sends
last usable repaired/original body on failure and counts obligation_send. It
still has no topic/addressee obligation. Revoked sources suppress either route,
including when revoked during rate waiting or quote fallback. Existing failed
notices retain their path. Do not count guard drops as voluntary model silence.

Checks share the answer's remaining deadline/output budget and existing context
limit; oversized evidence is unavailable, never silently truncated. Reuse existing
transport/fallback; at most three logical calls. Feature-off adds no model calls.
Per-purpose usage uses fixed speech_consistency_check/repair. Aggregate records
contain fixed status/count/group_hash only, not issues, proposals or body.

Required tests: test_speech_consistency and test_speech_consistency_runtime cover
bounds, one repair, all three mismatch categories, final-body checking, shared
budgets, revoked sources, @/name policy, disabled/scope cases, content safety,
provider failure and cancellation. Mocked verdicts prove routing only.
Good: uncertain occupation stays uncertain after repair. Base: passed text
unchanged. Bad: check a pre-compression body, rewrite style or treat a real-@
check failure as permission for optional speech. Correct: check final content,
retain obligation priority and validate sources again before delivery.

## F5 repaired single-group activation (2026-10-25)

Under the user's delegated choices and explicit continuous implementation
authority, F1-F4 are active in the previously approved single group. Four flags
(intent/gate/probe/consistency) share that explicit scope; private/legacy proactive
remain off, probabilities 0.2/0.5 unchanged. Rollback closes all four flags and
retains scope. Source baseline 80c89e8, full suite 5748 passes with the exact 18
frozen research failures and no new failures. Old P6 evidence is unchanged.

New ignored reports/speech-f5/ owns the fresh >=72-hour window, 100 blank review
slots (50 ordinary spontaneous/30 voluntary silence/20 real @) and separate name
review. Lottery/withdrawal/stale/consistency drops are controls, not voluntary
silence. Previous human thresholds remain frozen. Activation is complete; human
acceptance is pending, never inferred from health or mocked judgments. No
automatic later review is scheduled. See the standalone F5 research record.

## F5 live review rollback (2026-10-26)

The repaired cohort is stopped after retained replies demonstrated unsupported
explanations of a known generation failure and a consistency false negative.
All four experiment flags are off; explicit scope and baseline direct behavior
remain. See F5 research/f5-interim-regression-rollback.md for bounded samples and
persistent counts. No human acceptance passed or automatic reactivation exists.
A consistency pass is not factual proof; required-speech inconsistency override
is an observed quality limitation. Gate event names ending in pass still require
reading the passed field. Current process counters are not cross-restart totals;
consistency-drop e2e currently omits the check and must not be used uncorrected.
Keep old negative evidence and do not fill human labels from automated counts.
