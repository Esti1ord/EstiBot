# Direct expression cleanup (2026-11-20)

## Goal and evidence

The user requested fewer defensive speech constraints and less habitual hedging.
This is an authorized expression-policy change, not a new participation study.
Baseline: `89c0eb9`. The hypothesis is that separating subjective stance from
uncertain factual claims removes an unnecessary reason to qualify ordinary
opinions. This does not establish prompt wording as the only cause of caution.

Local inspection of the most recent 50 send-start records found six occurrences
of one common possibility marker, three approximation markers, two evidence-scope
qualifiers and one explicit uncertainty phrase. These are substring counts, not
an error rate: some qualifications were relevant to estimates or factual limits.
No raw messages, identifiers or production prompt snapshots are included here.

The sampled actual request used the concise native controller. Its compiler
replaces the long voice and optional discipline blocks, while retaining the
administrator persona. The broad uncertainty sentence in the default persona
was present; the legacy blanket prohibition on unsupported judgments was not.
Changing only the long voice rules would therefore miss the active path.

## Implementation and boundaries

- `conversation_voice.DIRECTNESS_RULE` is shared by normal/default and independent
  role generation/editing through the existing organization rule, and by concise
  native answering through `CONVERSATION_POLICY`. It permits direct opinions,
  preferences and contextual banter without compulsory balance or disclaimers.
- Replace the broad default-persona uncertainty instruction with a distinction
  between subjective stance and the particular unverified factual claim.
- In legacy rules, narrow evidence requirements to factual claims/numbers and
  retain conditions/reminders that affect the answer or practical action. Remove
  the blanket restriction on using group banter naturally.
- Preserve source attribution, factual and arithmetic consistency, genuine
  uncertainty, administrator role selection and truthful tool receipts. No word
  filtering, automatic replacement, new editor call or new runtime switch.
- No changes to participation, proactive/private-message settings, group
  isolation, model routing, deadlines, queues, tools or ongoing day-probe sources.
  No group-specific persona file edits.

## Verification

The first targeted run passed 101 tests. The recorded release-focused invocation
passed 200 tests with zero failures/errors/skips and matching JUnit totals:

```bash
./venv/bin/python scripts/verify-tests.py \
  --output-dir /tmp/qq-direct-expression-check-20261120 \
  tests/test_concise_controller_prompt.py tests/test_expression_rule_retirement.py \
  tests/test_role_policy_selection.py tests/test_conversation_voice.py \
  tests/test_response_discipline.py tests/test_conversation_expression.py \
  tests/test_prompt_service_module.py tests/test_main_model_finalization.py \
  tests/test_conversation_controller_runtime.py tests/test_group_role_prompts.py \
  tests/test_reply_compression.py tests/test_transcript_prompt.py
```

Tests inspect actual dispatched planning/final requests for both default and
independent roles, preserve original source messages and administrator content,
and require expression guidance once in the concise system. Existing fallback
equivalence, prompt budget and role-isolation checks pass. Delivery retains
direct opinions and legitimate uncertain wording unchanged. Changed Python
modules compile and `git diff --check` passes. This is a targeted suite, not a
claim of a full-repository pass.

Ten bounded GLM calls compared baseline/treatment with five invented cases:
preference, banter, arithmetic, absent date and quotation attribution. Each used
the concise policy plus an invented persona and the corresponding attitude
sentence, no real chat, no tools or QQ sends. Cases alternated variant order;
each call had a 17-second deadline and 768 output-token cap. Calls used the
existing provider/client with production usage recording disabled. Script and
synthetic results are local under `output/direct-expression-20261120/`.

Seven responses were complete; one treatment banter request timed out and both
attribution responses reached the output cap. Those results remain recorded,
without retry or treating truncated answers as successes. Both variants already
expressed a clear preference; both complete arithmetic answers were correct,
and neither invented a missing opening date. The date responses still included
some unnecessary follow-up language. This small smoke does not demonstrate an
overall naturalness improvement or an attribution regression/pass. Generation
variability, the synthetic context and the small output cap limit conclusions.

## Activation, rollback and next observation

After a scoped implementation commit, reload only the idle `qq-bot` service and
verify online/heartbeat status and errors in the new invocation. Keep the running
24-hour model comparison unchanged. Record activation below after verification.

Rollback is a scoped revert of this implementation commit followed by an idle
restart; preserve unrelated work and deployment configuration. Baseline files
remain available at `89c0eb9`. Observe real subsequent replies for unnecessary
qualifiers versus genuinely useful factual conditions. Do not equate fewer hedge
words with higher quality or add another classifier, forced style rewrite or
broader configuration change without corresponding evidence.

Activation completed on 2026-11-20 from implementation commit `bffbb34` after
all checked queues/tasks were idle. `qq-bot` restarted successfully; after the
first heartbeat the local state reported connected and online with zero error
lines in the new systemd invocation. The independent model-day-probe service
remained active. No real group test message was sent, so these health checks
do not establish the quality of subsequent live replies.
