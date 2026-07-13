# Phase 7: Deterministic Naturalness Guard

## Objective

Add a deterministic post-generation guard that catches clear assistant/report/meta
failures, permits at most one targeted direct regeneration, suppresses unsuitable
proactive output, and leaves good first-pass group-chat replies untouched.

## Contracts

1. Add pure immutable `NaturalnessContext`, `NaturalnessAssessment`, fixed failure
   reason, and action contracts under `model_output` or a focused pure module.
2. Context contains fixed route/ReplyBrief mode/detail/stance/fact mode, list/
   paragraph allowance, and bounded recent-bot repetition data only. Content-
   bearing fields are hidden from repr/diagnostics and never passively logged.
3. Separate hard output safety/artifact enforcement from soft naturalness checks.
   Hard cleanup remains deterministic; soft checks never silently rewrite normal
   wording with templates.

## Detection requirements

- report/source headings and evidence/provider narration;
- assistant/AI/system/prompt/meta language;
- excessive bullets/numbered lists when the current task did not request a list;
- unnecessary multi-paragraph output for fragment/one-sentence briefs;
- repeated or stacked disclaimers/uncertainty phrases;
- visible silence/output-contract explanations;
- substantial repetition of recent bot wording;
- clear violation of selected detail/stance/session serious clamps, including
  teasing in serious/empathetic contexts and report prose in casual turns.

Use bounded exact patterns and contextual thresholds. Ordinary Chinese containing a
single word such as “根据”, legitimate requested lists, searched factual answers,
technical short explanations, URLs selected by the bridge, and natural uncertainty
must not be false positives.

## Generation behavior

1. Good first-pass direct output is accepted with no extra model call.
2. Empty or clearly failed direct output receives at most one regeneration total.
   The retry contains the original prompt plus one fixed targeted instruction for
   the failed dimension; it does not expose internal scores/rules or create a
   self-critique/report task.
3. The combined empty/naturalness retry budget is one: no path can make a third
   direct generation call. A second unsuitable output is hard-cleaned/finalized or
   returns the existing visible failure behavior according to fixed policy.
4. Proactive naturalness/meta/repetition failures are suppressed, not regenerated,
   because the insertion window may have passed.
5. Preserve search evidence/trace selection, direct/proactive character caps,
   CQ/reply prefix, artifact stripping, generation fallback, and failure semantics.
6. Guard exceptions fail safely: direct retains a bounded cleaned answer when safe;
   proactive suppresses. Never log output/reply/prompt/error text.

## Runtime and observability

- Attach a content-safe fixed naturalness context to structured/legacy prompt
  transport without parsing rendered prompt prose.
- Add `NATURALNESS_GUARD_ENABLED=true` and exact off rollback to Phase 6 behavior.
- Metrics/admin expose fixed reason/action, first-pass accepted count, retry count,
  retry-success/failure count, proactive-suppressed count, and repair-rate bucket.
  A high repair rate is a prompt-compiler regression signal, not success.
- No additional model call for proactive and no live/model/network traffic in tests.

## Tests and gates

- Every detection family plus false-positive matrix for normal chat, technical,
  searched, uncertain, requested list, punctuation, code/URL, and short teasing.
- Direct first-pass/no-retry, empty retry, each targeted retry reason, total call
  cap=2, second-output handling, fallback/provider failure, guard exception.
- Proactive suppression before send, no retry, stale-window behavior, existing
  silence/repetition/search contracts.
- Exact off rollback, structured and legacy prompt transport context, copy/pickle/
  hostile inputs/repr/diagnostics/privacy.
- Offline guard replay proves AI/report failures fall while normal acceptance remains
  high and repair rate remains low; evaluator detects mutations.
- Naturalness, group/user/session replays, strict search evaluator, full suite,
  compile/shell/diff/static privacy pass.

## Rollback

Disable the guard. Generation/output behavior returns exactly to Phase 6; existing
hard cleanup remains.

## Non-goals

- Do not learn from feedback yet (Phase 8).
- Do not run a second model as a judge.
- Do not regenerate proactive replies.

