# C2 authorized real-context development comparison

Date: 2026-10-27. Implementation baseline `9d8ca02`; C2 implementation `1dbd032`.
This document freezes conditions before the single live request batch. It is a
new experiment record, not an amendment to earlier C/C1 negative evidence.

## Goal, permission and hypothesis

The user explicitly allowed sending the necessary preceding context of the
24 user-reviewed development scenes to the configured official DeepSeek API.
This consent covers this offline comparison, not unrelated groups, restoration
of proactive speech, deployment, or QQ messages. No repeated permission request
is needed for these authorized inputs. Human ratings remain human work.

Question: with the same accepted participation/social plan, does C2's resolved
source/recipient handoff improve expression attribution and continuity? Only
that post-plan handoff differs. C1 is control; C2 is treatment. D1 language
instructions, compression changes, D3 checking and E2 delta redecision are not
added. This study does not independently evaluate participation or natural
trigger/chance-gate coverage, and does not recreate the historical running bot.

## Materials and pre-request source check

Use the existing 24 local real-context scenes. They are purposively selected,
partially overlapping development episodes, with AI-assisted labels subsequently
reviewed/amended by the user. They are not a blind independent confirmation set.
The old human labels and historical-output ratings are never sent to the model.
No scene's after-turn arrivals or subsequent evaluated historical answer is sent
as future evidence.
Earlier bot statements already inside the chronological context stay attributed
as earlier statements, not factual proof or preferred examples.

Preflight revalidated 530 distinct exported original rows: zero source
mismatches or recall/deletion exclusions. Bind original file/line fingerprints,
group identity and actual detail supplements; recompute the exported projection
rather than trusting its text or mention flag. Every provider call checks this
again before and after await. Any invalidation stops requests and removes only
the new run's derived artifacts; it never overwrites the user's original form.

Only selected predecision context/current/earlier quote sources enter the model:
633 occurrences representing 505 distinct originals (overlap across cases is
retained and explicitly not counted as independent sampling).
Structural account and message IDs use per-case aliases; source prose and names
are unchanged. Other groups, binary images, archived tool outputs, memory reads
and later dialogue are not loaded. Missing image/tool/reference evidence remains
explicit. The current configured administrator role is frozen in both arms; the
historical exact model input and role state are not claimed to be reconstructed.

The largest prepared serialized prompt is 64,524 characters and 79 messages
before the answer loop's control additions; the original shared 100,000-character
budget remains authoritative. No low-budget case is silently removed or rerun.

## Shared planning and comparison procedure

1. The original answer loop and `RepairController` sample one common plan (or
   optional silence). Real platform @ still forbids skip. Non-@ cases are host-
   selected optional observation opportunities, not evidence of live admission.
2. After a valid plan, a scripted expression sentinel terminates the planning
   pass without a provider body call. It is not saved as a reply or fed to either
   expression arm. Report common provider calls and logical replay separately.
3. Both arms replay the exact common provider turns through the same validators,
   retaining their output-token/round cost and repair usage. They then independently
   generate expression using C1 or C2. The accepted plan and action must match.
   Subtract common planning time from each arm's original 150-second allowance.
4. Alternate expression-arm order by case; run at most two cases concurrently.
   A common silence or planning failure is preserved in both result records but
   counted as one shared model decision, not two independent successes.
5. Create a locally randomized A/B review with all human fields empty, plus a
   separate mapping. Do not expose model-declared action as human annotation.
   Original user labels remain untouched. Failures and missing outputs stay in
   the review and denominator, with missing evidence eligible for null scoring.

Same configured official primary for every actual request, reasoning off,
20-second request timeout, 768 output tokens/request, zero transport retries or
fallback, 8 loop rounds, 24,576 logical output-budget tokens, 100,000 context
characters, and 192 actual-provider-call global fuse. No external tools, editor,
consistency reviewer or QQ sender. These are development conditions, not a new
production route or proof that runtime latency will match this replay.

## Implementation and verification

`scripts/evaluate-conversation-context.py` composes existing archive fingerprints,
read-only deletion owners, persona resolver, transcript/A1 compiler, C1/C2
controllers, native answer loop and official transport. It imports no runtime
and writes only a fresh study output directory. Files use mode 0600 and directory
0700; restore process umask even on failure. No hidden reasoning or provider
credentials/diagnostics enter saved results. Passive output contains counts and
fixed statuses only. Contentful artifacts remain ignored local reports.

19 invented tests cover source/details tampering, recalls, deletion, cross-group
and future-input exclusion, source loss during completion, identical frozen
plans/token costs, common silence accounting, blind empty scoring, official-only
routing, zero-network preflight, output cleanup and process umask restoration.
Together with expression and existing study-runner tests, **36 passed** in
0.63 seconds. Earlier local preflight exposed an incorrect assumption that the
rendered envelope directly carries visible history; fixed the caller to use the
existing `transcript_prompt.visible_history` owner before any provider request.

```sh
./venv/bin/python -m pytest tests/test_conversation_context_replay.py tests/test_conversation_expression.py tests/test_conversation_social_study_runner.py -q
./venv/bin/python scripts/evaluate-conversation-context.py --input-dir reports/conversation-real-context-review --output-dir /tmp/qq-hermes-context-real-frozen-preflight
./venv/bin/python scripts/verify-tests.py --output-dir /tmp/qq-hermes-context-replay-verified
./venv/bin/python scripts/evaluate-conversation-context.py --input-dir reports/conversation-real-context-review --output-dir reports/conversation-c2-real-context --live
```

## Predeclared interpretation and next gate

No numeric semantic pass is inferred from parsing, completion, shorter text or
model self-evaluation. Report body completion, failed/shared-silent cases, actual
provider calls/tokens and time separately. Human review judges recipient/source
correctness, preserved facts/unknowns, action appropriateness and integer 1–5
naturalness. A preference can be A, B, tie or neither. Shared silence has no
naturalness score. No fixed plan is presumed correct merely because it parsed.

This 24-case development comparison cannot satisfy F's fresh 120-case semantic
confirmation or the later single-group >=72h / >=100-judgment online window.
Even positive human development feedback does not automatically enable a stage.
Do not retune and rerun this same batch to manufacture a win. Preserve failures
and plan the next independent variable against the actual observed limitation.

## Results and rollback

The one live batch completed all 24 case records on the configured official
`deepseek-flash` route, with no fallback/retry. It made **65 actual requests**:
27 common-planning requests, 19 control expressions and 19 treatment expressions.
Provider completion tokens total **5,819**; zero transport failures and zero
truncated requests. Shared-prefix replay is not counted as additional requests.

| Outcome | C1 control | C2 handoff |
| --- | ---: | ---: |
| Completed expression | 19 | 19 |
| Common model silence (one decision per scene) | 4 | 4 |
| Common planning failure | 1 | 1 |

All 19 completed pairs used exactly the same accepted plan and delivery. There
were 13 real-at scenes: 12 yielded both bodies; one failed common planning after
two invalid source-reference submissions (`controller_focus_refs`). That failure
is not reasonable silence or successful speech obligation. The offline tool does
not implement a platform failure notice; do not mistake these numbers for the
production real-at fallback contract. It was not rerun or repaired by weakening
reference validation. Both attempts are retained in private run artifacts.

Total provider request durations summed to 132.301 seconds, median 1.985 seconds
per request. These overlapping concurrent durations are descriptive; they are
not total wall time or production end-to-end latency. All source/script hashes
remained equal to their pre-request values; original user labels stayed unchanged.
Hidden reasoning was excluded from saved turns. Source checks remained clean.

The blind packets contain **zero completed human evaluations**. Completion and
matching recipients do not prove attribution, factuality or naturalness. There
is no declared C2 winner or passed semantic gate. Private artifacts are under
`reports/conversation-c2-real-context/`, with `README.md`, `review.md`, blank
`review.json`, separate `blind-map.json`, inputs/conditions, per-case outcomes,
provider calls and a machine-only `run-audit.json`. Future use must revalidate
original sources and deletion state; these exports are not automatic subscribers.
The failed/common-silent records remain visible to reviewers and in accounting.

Full verification at `/tmp/qq-hermes-context-replay-verified` completed with
**5985 passed / exact 18 frozen research failures / 1 skipped / 0 errors / 0
unexpected failures**, 6004 accounted tests, 720.687 seconds. The actual pytest
exit is **1**, not all-green. All 606 source/test fingerprints and the frozen
failure inventory remained unchanged. The independently frozen live script and
package hashes also matched afterward. Python compilation and scoped whitespace
checks passed; the repository has no configured separate lint/type-check runner.

Final service/config inspection found the existing service active/running, with
A1/B and candidate-stage values unset and F5 intent/gate false. This work issued
no service-control or group-send commands. Human evaluation remains the immediate
next dependency; do not spend another real-history batch before reading it.
No service/configuration activation. Removing this offline evaluator does not
change runtime behavior; `9d8ca02` is the pre-study rollback point. Candidate
selection remains blank/default off, and existing source/permission boundaries,
old F5 shutdown and ordinary-group behavior are unchanged.

## Implementation checkpoint

Evaluator/test/spec implementation commit: `a53113d`. The staged evaluator hash
matched the one used in the single live run, and the staged test hash matched
the full verification manifest. Final source revalidation still matched all 530
originals. Only the new evaluator, its invented tests, applicable specs and
research status were committed. Real review material, provider output,
credentials and unrelated working-tree edits stayed out of Git.
