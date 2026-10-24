# F4 — final-body semantic consistency

## Goal, authority and baseline

Baseline: F3 `b0aba2d`. This phase addresses the incident's loss of uncertainty,
unsupported facts and altered speaker/subject relations between understanding
and final speech. The user delegated remaining choices and requested continuation
through the remaining repair plan. F4 is separate from F3 freshness and F5 live
activation. Mocked judgments validate execution contracts, not semantic accuracy.

Hypothesis: a bounded consistency check and one targeted repair reduce these
three factual drift categories. It does not judge taste, style, length, topic
choice, naturalness or whether real-@ speech answers the preceding question.

## Variable and implementation

`CONSISTENCY_GUARD_ENABLED=false` is independent and only effective when scoped
speech intent and native prerequisites are active. No understanding/intent schema,
participation decision, probabilities, model route, corpus or naturalness rules
change. The answer agent's existing budget defaults are named constants with
identical values (24576 output tokens and 100000 serialized context characters).

The runtime captures the last visible answer-session context, excluding hidden
reasoning, and copies the final understanding and intent proposals. A request-local
closure checks the final body after optional compression and normal cleanup,
before envelope composition. The checker sees explicit proposals, existing
conversation/tool evidence and draft as data under a fixed system instruction.
No new retrieval or tools. Oversized evidence makes review unavailable instead
of silently deleting evidence to fit.

The strict JSON verdict has exactly `consistent: bool, issues: list[str]`.
Reject duplicate/extra keys, invalid types, empty issues on inconsistency, issues
on consistency, more than eight issues, issues over 400 characters, truncated
responses and tool calls. A consistent body stays byte-identical. Inconsistency
permits one targeted repair followed by one recheck. Normalize and apply existing
output safety checks to the repair before checking the text actually to be sent.
There is no additional naturalness retry or second consistency repair.

All review calls reuse the existing native transport and configured fallback,
with separate fixed usage purposes `speech_consistency_check/repair`. They consume
the original answer's remaining output budget and deadline, including elapsed
compression time. Existing compression retains its own pre-existing token budget;
F4 does not expand it. At most three logical calls (check/repair/check), each with
the existing bounded fallback behavior. Cancellation propagates.

## Chosen failure policy and boundaries

- Optional/name speech: inconsistent after repair or unavailable check => successful
  `speech_consistency_drop` silence, no fallback text, send history or cooldown.
- Real outer @: use the repaired draft even if recheck disagrees. If no safe repair
  is obtained, retain the last usable body; record `obligation_send`, never claim
  consistency passed. Real @ requires speech, not a prescribed answer or topic.
- Source revocation: suppress all stale evidence, including real @. Check before
  and after model awaits and again under the send lock/quote fallback. This
  preserves deletion authority rather than treating obligation as permission to
  disclose revoked sources.
- Independent feature-off behavior has no review calls or new model prompts.
  Failed-generation notices stay on their existing path.
- Proposals/issues/drafts remain request-local. New aggregate logs contain fixed
  outcome/reason, group hash and count only. Review model results are not added to
  contentful trace messages; usage and diagnostic counts remain observable.
- No private scope, group merging, new credentials, unrelated speech route or
  public URL policy changes. Restart discards request closures. Rollback: close
  CONSISTENCY_GUARD_ENABLED; full experiment rollback closes intent/gate/probe
  too while retaining explicit group scope.

## Reproduction and results

Invented tests: `tests/test_speech_consistency.py` and
`tests/test_speech_consistency_runtime.py`. They cover unchanged consistent text,
three issue categories, one repair/recheck, malformed verdicts, unavailable
transport, deadline/token/context exhaustion, source revocation, cancellation,
reasoning exclusion, input immutability, final compressed body, optional/name vs
real-@ behavior, safe counters, shared remaining tokens, disabled/scope behavior
and deletion during send waiting. No live model or QQ send is used.

Test-first module collection failed because the implementation did not exist.
Initial focused speech/usage suite: 232 passed. After adding remaining-budget
coverage, consistency-runtime plus compression tests: 41 passed. Compilation and
diff checks passed. Full verification uses:

```sh
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py
./venv/bin/python scripts/verify-tests.py --output-dir /tmp/qq-hermes-speech-f4-full
git diff --check
```

Full regression: **5748 passed, 18 exact frozen failures, 1 skipped**, no errors
or unexpected failures; 611.676 seconds, pytest exit 1 retained. Reported
and accounted totals match; the failure set equals F3 exactly. All 586 source
fingerprints remain unchanged. Evidence: /tmp/qq-hermes-speech-f4-full/ with
manifest.json, result.json, junit.xml and pytest.log. Pre-existing workspace edits
are preserved.
The owning commit is titled `fix(speech): check final body against grounded intent`;
F3 is the rollback point for this independent code variable.

## Limitations and next gate

A model can misjudge consistency or produce an ineffective repair. Human quality
acceptance has not passed. F3's 30-second freshness limits may suppress work made
slower by F4; do not tune deadlines/probabilities to hide that result. Real-@ fallback
can still contain unresolved factual problems because mandatory speech has priority.
F5 must start a fresh cohort, retain the failed old cohort, record the three entry
classes separately and apply the already frozen human thresholds over >=72 hours.
