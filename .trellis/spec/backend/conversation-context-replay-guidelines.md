# Authorized real-context C2 replay

## 1. Scope / trigger

Use the standalone offline evaluator after explicit authorization for the selected
real review scenes. It has no runtime import, QQ transport, tools, deployment or
memory writer. The current authorization covers the existing 24-scene development
batch to the configured official primary; it is not general cross-group consent.
Old user-reviewed labels remain development evidence, never new A/B scores.

## 2. Signatures

```sh
python scripts/evaluate-conversation-context.py --input-dir PRIVATE_REVIEW --output-dir NEW_PRIVATE_RUN [--live]
```

`Sources.validate()` recomputes original exported projections and returns safe
counts. `prepare(case, bot, persona)` renders predecision material through A1.
`pair(prepared, complete, available, candidate_first=False)` samples common
planning and generates paired C1/C2 bodies. `review_packets` leaves all human
judgments null; `render_review` displays original context and blinded output.

## 3. Contracts

- Default preflight performs zero provider calls. Live requires the existing
  configured official DeepSeek endpoint and credential; no alternate route,
  fallback or retry. No new network purpose or provider is inferred from failure.
- Revalidate file/line fingerprint, group, actual `.details` binding, recall and
  existing episodic deletion/disable overlays. Reconstruct text, speaker,
  quote/@ and completeness; do not trust export text merely because a manifest
  exists. Check again before/after each provider await and before publishing.
- Only selected context, current and earlier quote sources enter prompts.
  Original historical evaluated outputs, later arrivals, user labels and examples
  are excluded. Prior bot statements already inside context are not proof.
  Structural identifiers use local aliases; source prose remains unchanged.
- The existing persona resolver and transcript/A1 compiler own role/source
  semantics. Preserve missing media/tool/reference evidence and current-message
  time. Do not invent old tool activity or reconstruct absent private memories.
- One C1 planning prefix is sampled and replayed through both original loops.
  A synthetic body ends planning only; it never enters model evidence or review.
  Real @ cannot skip; non-@ scenes are host-selected optional opportunities.
  Same accepted plan, social action, original round/token/repair budgets and
  remaining time in both expression arms; only C2 handoff differs.
- Record provider calls once. Replayed shared turns consume logical budget but
  are not repeated requests; common silence is one model choice, not two
  independent positive examples. Planning failures remain in both results.
- A fresh output directory uses 0700/0600, with umask restored even on exception.
  Preserve the source form. Source invalidation removes the new derived output,
  never silently restores old records. Existing local review exports still need
  revalidation before future use; they are not an automatic deletion subscriber.
- Saved turns contain visible content/tool controls only, never hidden reasoning
  or raw provider diagnostics. Passive progress uses counts/fixed statuses.
  Review files and separate A/B mapping stay ignored and private.

## 4. Validation / error matrix

| Condition | Outcome |
| --- | --- |
| Unknown group/path, changed source/details/projection, future context | Fixed source error; no replay |
| Recall/deletion during completion | Cancel remaining generation; remove new derived run |
| Unofficial endpoint or missing configured credential | Zero requests; fixed route error |
| Shared optional silence | One common decision, no expression calls |
| Shared planning failure or spent time budget | Preserve failure, no fabricated body |
| Body failure/truncation or original-loop budget exhaustion | Retain result; no rerun to win |
| No human score | Null; never infer correctness from accepted plan/status |

## 5. Good / base / bad cases

Good: both arms use one accepted recipient/point/unknown plan, C2 resolves its
source relationships, and a human compares the resulting wording in original
context. Base: local preflight validates all inputs without calling a provider.
Bad: independently sample plans and attribute a participation difference to C2,
feed historical later answers as context, or copy old naturalness into new scores.

## 6. Tests required

`test_conversation_context_replay.py`: invented source/detail tampering, recalls,
deletions, group/time isolation, no human/future leakage, stable aliased targets,
shared plan/token equality, real-at and optional silence, source cancellation,
blind null scoring, hidden-reasoning exclusion, official-only route, zero-network
preflight, private modes, derived-output cleanup and umask restoration.
Retain expression and previous social-runner regressions plus full verification.
Freeze the script hash as well as package/test fingerprints for the live run.

## 7. Wrong versus correct

Wrong: count common silence twice as a C2 improvement, call plan validity semantic
acceptance, or enable a candidate because a development batch completed.
Correct: report shared decisions and expression coverage separately, keep all
human fields empty, and retain the fresh confirmation/online acceptance gates.
