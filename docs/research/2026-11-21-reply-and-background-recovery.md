# Reply and background recovery audit

Baseline: `36b8f45`. The user requested fixes for the observed failures plus a
whole-project regression audit. Scope is delivery/transport correctness and the
existing background model adapter. No participation, persona, proactive, group
admission, provider route or daily spending-limit changes are introduced.

## Observed failures and additional findings

Three actual reply failures were retained on the morning of 2026-11-21:

1. A valid send was deferred for arriving context. The next two attempts encoded
   `end_turn` as a string rather than a JSON boolean. The shared repair exhausted.
2. Voice output was confirmed, followed by a successful `finish_reply`, yet an
   empty-reply notice was sent. View projection had fallen back to the transcript
   path. The inner controller was absent, so receipt sharing was skipped, while
   the outer text-delivery owner still existed and treated empty prose as failure.
3. After reads and an understanding repair, the last completion returned only
   tool-call markup in prose. Transport classified it as successful text; output
   cleanup removed it, and the loop reported its exhausted round budget.

These are distinct from yesterday's recipient-string repair. No private messages,
identifiers, tool arguments or prompts are copied into this record.

Cross-layer review found the same receipt defect could affect drawing, daily
reports, stickers and wordclouds. It also found `send_text` advertised a 10000-char
body and the loop accepted 70000-char arguments, while the native parser still
enforced its generic 6000-char argument limit. Escaped Chinese text could fail
before reaching the corrected loop.

Today's pre-audit background calls included 34 organization timeouts, 16 responses
without extracted text, and 14 successes. Fact extraction/context summaries also
encountered HTTP 500 and empty content; their existing ordered backups recovered.
Provider HTTP 500 is not a local transport exception that can be eliminated here.

## Implementation

- Normalize only unambiguous true/false strings for `send_text.end_turn` before
  schema validation. False must remain false; arbitrary truthiness is forbidden.
- Share confirmed action receipts before the inner controller eligibility check.
  No queued/accepted job is treated as delivered without a real receipt.
- Reuse the existing formatting reviewer in native parsing to classify markup-only
  output as `invalid_tool_calls`. Existing ordered fallback receives the unchanged
  session within the existing budget; never execute prose as a tool invocation.
  Ordinary text, quoted/code examples, native calls and usable prose before a
  tool-markup tail retain their prior behavior.
- Share the 70000-char argument cap between native parsing and text-control
  parsing. Preserve the body schema, directory checks and other tools' limits.
- Use `reasoning_effort=none` for the measured GLM model when thinking is disabled.
  Keep other routes' controls intact. Clarify existing time-field requirements in
  the memory prompt instead of weakening storage validation.

## Controlled external probes

All probe inputs were invented, without real history, QQ messages or memory
writes. Two short JSON requests compared the deployed GLM control and the existing
first backup. The former returned HTTP 200 / finish=length, zero content and 1992
reasoning characters in 3.27s; the backup returned valid JSON in 3.00s. GLM with
`reasoning_effort=none` returned content in 1.35s with 16 reasoning characters.
The alternative enable_thinking controls still returned 1280 reasoning characters;
they were not selected. This is compatibility evidence, not a latency benchmark.

A full-format invented memory probe returned content promptly after the adapter
fix but failed schema validation. Repeating with the actual predicate catalog
identified an unknown time combined with a guessed date. The prompt now states
the already enforced endpoint rules explicitly. The failed probe is retained as
negative evidence; natural-language/schema correctness is not guaranteed by the
transport repair. Follow-up results and test/deployment evidence are below.

The same four-source probe with the clarified time description completed in
4.38s, returned two assertions, passed the real normalization/schema validator,
and left unknown-time endpoints null. Aggregate artifact:
`/tmp/qq-hermes-memory-recovery-probe-20261121.json`. No returned assertion was
written to a production memory store.

## Verification, boundaries and rollback

Initial focused regression: 133 passed after correcting the new test's assumption
that empty-provider recovery would use exactly one model round. The tested matrix
covers five async tool families, controller/no-text-tool/projection-fallback
paths, explicit finish and later model failure. All QQ/model I/O is mocked in
automated tests. The external probes are separate and synthetic.

Final targeted run: **527 passed, zero failed/errors/skips**, covering twenty
test modules across action/text tools, native parsing, thinking controls,
three-route fallback, reply formatting/targets, controller recovery, failure
notices, forward cards, all-group capability, finalization and memory storage/
organization. Evidence: `/tmp/qq-hermes-recovery-final-targeted-20261121/` from
`scripts/verify-tests.py`. Compilation and `git diff --check` passed.
The full-project audit started before the final memory-prompt clarification and
invalid-name parser check; this targeted run covers those final changes too.

### Full-project audit and baseline comparison

`python3 scripts/verify-tests.py --output-dir /tmp/qq-hermes-full-recovery-20261121 tests`
completed in 1133.4 seconds: **7927 passed, 80 failed, 3 skipped**. This was not a
green full suite. All 18 registered frozen-research failures reproduced and were
left intact. The other 62 were rerun on detached baseline `36b8f45` using the
project virtualenv: 50 passed and 12 failed. That checkout contained no deployment
`.env`. Evidence: `/tmp/qq-hermes-recovery-baseline-results-20261121/`.

The same 62 cases on the repaired tree, using the project virtualenv, production
SQLite preload and explicit test-only empty direct-route overrides plus
`DRAW_ENABLED=false`, produced **51 passed, 11 failed**. The remaining eleven
are the same baseline failures, except the SQLite failure correctly disappears
with the deployment's already-installed fixed library. This recheck does not
alter `.env` or production routing. Evidence:
`/tmp/qq-hermes-recovery-isolated-failures-20261121/`.

The 51 resolved test-environment failures comprise missing jieba in the initial
interpreter, missing SQLite preload and inherited deployment model/draw settings.
Use `venv/bin/python` with
`LD_PRELOAD=/home/roxy/qq-hermes/deploy/sqlite/.runtime/libsqlite3.so.0` and isolate
`DIRECT_FAST_MODEL_ALIAS`, `DIRECT_STRONG_MODEL_ALIAS`, `DIRECT_CHAT_MODEL_PROVIDER`,
`DIRECT_CHAT_MODEL_URL`, `DIRECT_CHAT_MODEL_BASE_URL`, `DIRECT_CHAT_MODEL_API_KEY_ENV`
and `DRAW_ENABLED` when reproducing the older fixtures. Do not change runtime
code to make a fixture inherit a different production provider.

Remaining pre-existing follow-ups, not silently reclassified as passing:

| Cases | Existing discrepancy | Scope |
| --- | --- | --- |
| 2 | Admin exact-key assertions omit primary congestion metadata | Old test expectations |
| 3 | Tests still expect retired `/context` command routing | Old test expectations; do not restore the command |
| 1 | Prompt test expects a deliberately removed restrictive sentence | Old test expectation; do not restore the sentence |
| 1 | Long-reply test assumes a string instead of a forward-card node | Old test expectation; keep 200-char forwarding |
| 3 | Historical context replay references removed `native_chat.is_official_deepseek_endpoint` | Offline evaluation entry repair candidate |
| 1 | Mandatory transcript material totals 6110 chars under an invented 6000-char budget | Existing low-budget compiler gap; deployed budget is 48000 |

No newly failing case was found in this comparison. This is not a claim that the
eleven remaining baseline problems, the eighteen frozen failures, or every
possible model mistake have been solved. Python compilation covered 281 modules;
all five deployment shell scripts passed syntax checks.

An independent artifact check overlaid only the staged fix onto the detached
baseline, without the unrelated Strata/watchdog work or deployment `.env`:
**235 passed, zero failures/errors/skips** across nine key modules. Evidence:
`/tmp/qq-hermes-recovery-scoped-artifact-20261121/`. This also verified the new
GLM tests do not depend on another session's uncommitted helper signature.

Group isolation, source revocation, real-mention obligation, single repair,
time/token/call bounds, two-message cap and >200-char forward cards are preserved.
No reset of the exhausted daily organization quota or real-history replay is
performed. Natural traffic is required to assess long-term error reduction.

Rollback is a scoped revert of this fix and an idle bot restart. Preserve existing
uncommitted Strata endpoint and watchdog work; do not bundle it into the fix.

## Deployment

Implementation commit: `e787348`. Activated on 2026-11-21 after all chat/media/
organization work was idle. The restarted service was active and online, with
heartbeat age 13.65 seconds, no queued or in-flight replies and zero
ERROR/Traceback/CRITICAL lines among 260 records from the new invocation.
This verifies startup health, not long-term live behavior. No synthetic QQ
message was sent, no provider route was switched, and the organization daily
quota was not reset.
