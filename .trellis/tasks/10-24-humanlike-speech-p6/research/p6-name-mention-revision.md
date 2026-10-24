# P6 revision: model-interpreted name candidates

## Goal, authorization and baseline

The user requested this revision on 2026-10-24 before the long review period:
names must wake interpretation, with the model distinguishing speech addressed
to the bot from discussion about it, then deciding whether a reply is needed.
Baseline: c38a5b0 (code c27be26). Preserve the short initial activation as a
separate incomplete cohort; begin a new review window after deploying this change.
Do not reset or overwrite negative evidence or any completed human labels.

## Variable and hypothesis

Only name-candidate admission and the resulting lottery exemptions change.
Existing configured name/alias matching wakes the same native understanding
stage. No keyword rule decides semantic address or response necessity. Model
addressed_to remains truthful; a name is never converted into a real platform @.
Hypothesis: this avoids randomly missing direct calls by name while retaining
silence for closing remarks and optional participation for incidental mentions.

## Implementation contract

- Within the already approved speech scope, a name candidate skips the initial
  opportunity draw and receives its own queue trigger, speech_name_mention.
  The queue mints its mode; inbound underscore fields confer no authority.
- The existing understanding stage decides original addressee. If addressed to
  the bot, proceed without engage lottery. The intent stage and skip_reply still
  allow silence: name calls do not acquire obligatory speech or failure notices.
- Incidental/unknown addressing draws the existing engage gate after understanding.
  A miss ends the request before intent/body. Revisions reuse the same draw.
  A winner proceeds through existing content-driven participation and send gate.
- A substantive reply with final model-understood bot addressing is exempt from
  the send draw. Use final request-local state, never an inbound field or stale
  interpretation. Such replies are not counted as spontaneous probe samples.
- Switch/scope/source checks remain in force through queue/model/send wait,
  including rejected-quote fallback. Real @, other groups, defaults, models,
  provider budgets and the .2/.5 ordinary-message probabilities stay unchanged.
- The opportunity understanding feedback must not reintroduce the legacy
  invitation prerequisite. Legacy feedback remains unchanged when disabled.

## Privacy, review and rollback

No extra classifier, external corpus replay, contentful logging or new permission
is introduced. Tests use invented events and mocked providers/QQ. Keep real group
identifiers and review records in ignored local files. Existing traces may aid
local human review; counts cannot establish correct semantic interpretation.

Keep the frozen quality thresholds and 50/30/20 quotas. Name-addressed replies
are a separate diagnostic stratum, not substitutes for spontaneous sends or
real @ samples. Do not fabricate ratings or claim zero observations as success.
On deployment archive the old local criteria/review/start receipt, then create a
new blank cohort and start timestamp. Document name review examples separately.

Rollback closes intent/gate/probe while retaining explicit scope and restarting
the existing service; reverting this revision restores c38a5b0 behavior. Any
confirmed regression remains evidence and triggers rollback. Long human review
and actual name-interpretation quality remain unfinished after mechanical checks.

## Tests and results

Six new real-entry integration cases failed before implementation, demonstrating
the baseline's lottery-before-name behavior. They cover addressed speech, no-point
silence, explicit skip, incidental engage miss, incidental send miss and incidental
success, plus truthful spontaneous classification. Validation continues below.

The expanded focused run passed 127 tests in 11.88 seconds. Final new name
coverage has 13 cases, including reinterpretation and revocation. Review found
that a post-understanding engage miss initially reached the generic model-silence
result; its explicit lottery reason now survives generation, processing and turn
trace classification. The first full attempt was interrupted for that correction
and is not release evidence (/tmp/qq-hermes-speech-name-full).
The name/send regression after correction passed 22 tests in 4.14 seconds.
Final full verification uses scripts/verify-tests.py with a separate output
directory /tmp/qq-hermes-speech-name-full-final and unmodified source fingerprints.
Compilation, shell syntax and diff whitespace checks pass. Actual live name
judgment quality remains a human-review question, not a conclusion of these tests.

## Final verification and activation

Full regression completed in 659.69 seconds: **5639 passed, exactly 18 frozen
failures, 1 skipped**, pytest exit **1**. The same-run verifier reports zero
unexpected failures/errors, matching totals and the exact frozen failure set.
All source fingerprints still match the invocation manifest. Evidence is in
/tmp/qq-hermes-speech-name-full-final/{manifest.json,result.json,junit.xml,pytest.log}.
No failures were suppressed, skipped or relabeled to obtain this result.

The service was restarted while its queue was idle. At 2026-10-24 15:18:23 +08:00,
read-only checks confirmed healthy service, connected OneBot, one selected group
with intent/gate/probe active, and an out-of-scope selector with all three inactive.
The original configuration file is byte-identical, native agent/action settings
are unchanged, and outside-scope understanding matches the pre-restart baseline.
Existing configured aliases recognize lowercase esti without changing aliases.
No synthetic QQ event/message or external corpus replay was used for deployment.

Before restart, private version-1 criteria, instructions, review CSV, deployment
receipt and current feedback snapshot were copied to reports/speech-p6/previous-v1/.
The old sheet had zero filled review rows; its short run remains incomplete.
Current local criteria and review sheets now identify name_mention_v2, with 100
blank base review slots and a separate name-case review CSV. The earliest possible
72-hour checkpoint is 2026-10-27 15:18:23 +08:00, conditional on all sample quotas
and human criteria also being met. No automatic later review is scheduled.

The owning commit is the implementation/activation checkpoint; c38a5b0 is its
exact previous committed rollback point. Unrelated user workspace changes remain
unstaged. Mechanical implementation and deployment are complete; live semantic
quality, reaction compatibility, latency review and P6 human acceptance remain open.
