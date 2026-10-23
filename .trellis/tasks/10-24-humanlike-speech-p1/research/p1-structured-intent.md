# P1: request-local speech-intent validation and offline replay

## Goal and hypothesis

Implement the content-proposal boundary required before a later answer loop can
form a point before participating. This stage tests structural correctness,
source membership and lifecycle, not whether the bot speaks more naturally.
The baseline is P0 commit `16ae02e`; the plan is `30772bd` P1. The user requests
completion of the entire staged plan, with separate validation and commits.

## Variable and baseline

Add one inert structured-proposal capability and its offline harness. There are
no runtime imports of this capability, no switch activation, model calls,
delivery changes, prompt changes in the live path, or storage changes. Existing
understanding and reply-action semantics remain unchanged.

Anchors stay `current`, as in the existing understanding schema. Plan section 11
explicitly excludes widening understanding anchors; the P1 table's mention of
window anchors is therefore limited by its requirement to match understanding.
No speculative future anchor list is introduced.

## Implementation

- `speech_intent.py`: strict schema, request-local SpeechIntent state, atomic
  submit, field-specific content-free rejection, dynamically owned image and
  observation catalogs, message-handle normalization, safe accessors, POLICY.
- True points require nonblank point/target/stance. False points allow omitted
  or empty optional payload; any supplied evidence still needs valid membership.
  answer/correct requires evidence or unresolved. Other stances can omit sources.
- Shape and conditional checks enforce 160 point characters, 8 evidence entries,
  80 reference characters, 4 unresolved strings of up to 240, and 8000 serialized
  argument characters. Strict booleans reject integer/string substitutes.
- Source revocation prevents result/accessor reuse and rejects new submissions.
  Invalid revisions retain prior accepted data; a rejection does not authorize
  downstream use without checking the submission outcome and availability.
- `speech_intent_replay.py`: fixture renderer preserving actual case speaker,
  fixture-only reads, caller-supplied step replay, aggregate-only CLI. Unlike the
  old understanding fixture's fixed current speaker, the approved P0 corpus has
  multiple current authors; the new renderer uses the source prefix, not gold.
- No provider mode or transport wiring is included. This P1 harness validates
  proposals and source rendering; it does not run an understanding/participation
  answer loop or synthesize proposals from approved labels. P2 owns loop replay.

## Privacy, deletion and rollback

The approved P0 corpus now contains user-supplied de-identified real examples.
Only local rendering is tested; the user approval is not extended to external
replay or additional archive extraction. New unit proposals and tool behavior
fixtures are invented. Tests do not make model, archive, image-download or QQ
requests. No fixture text, prompts or rejected values are copied into this record.

Request-local state uses the same targets and available callback shape as the
understanding owner. There is no persistence or independent source registry.
Errors and CLI summaries contain fixed field paths/codes/counts only. Explicit
result() can expose proposal content to the caller for later model feedback and
must not be used as a passive log. Reverting the isolated P1 commit removes all
new capability; no migration or production setting is involved.

## Tests and measurements

Test-first evidence: both new test modules initially failed collection because
the owners did not exist, retained locally in `/tmp/qq-hermes-speech-p1-red.log`
and `/tmp/qq-hermes-speech-p1-replay-red.log`.

After implementation:

- `./venv/bin/python -m pytest tests/test_speech_intent.py
  tests/test_speech_intent_replay.py tests/test_speech_intent_fixture.py -q`:
  154 passed (80 proposal checks, 41 replay checks, 33 fixture checks).
- All 32 approved cases render without expected labels and preserve current
  authors and actual_at metadata. Mutating gold does not change rendered inputs.
- Invented replay confirms source registration, rejected revisions, no socket
  access, rejected web/send tools, fixture-only image returns and content-free
  CLI aggregates. No human semantic score is computed.
- Required Python compilation passed.
- Full suite: 5411 passed, 18 failed, 1 skipped in 619.54 seconds; pytest exit
  status remains 1. All 18 failure identities exactly match the retained frozen
  research inventory. Unexpected failures and errors are zero; JUnit accounting
  matches. Local evidence is `/tmp/qq-hermes-speech-p1-full.log`,
  `/tmp/qq-hermes-speech-p1-full.xml`, `/tmp/qq-hermes-speech-p1-manifest.json`,
  and `/tmp/qq-hermes-speech-p1-full-result.json`.
- `git diff --check`: passed. Final staged check includes all new files.
- Inline `trellis-check` review found no runtime wiring, provider mode, new
  persistence or caller message mutation. `trellis-update-spec` review recorded
  the proposal/replay contract in the backend speech-intent guideline.

## Limitations and next stage

This is an inert validation capability, not a demonstrated speech improvement.
The user-approved labels retain known semantic review concerns from P0. Real
provider schema compatibility, full turn ordering and latency are P2 work. P1
structure tests do not establish an answer's truth or source sufficiency.

P2 has an explicit plan conflict: forced silence on no point versus mandatory
real-at response. User clarification was requested while independent P1 work
continued. P6 group and human criteria were also requested; elapsed time does
not constitute approval of a live experiment. Existing cost/time fuses and
private/proactive boundaries remain authoritative.

## Commit

The independent P1 commit contains this record and is its rollback unit; its exact
hash is reported in the handoff and can be resolved with
`git log -1 --format=%H -- qq_hermes_bridge/speech_intent.py`.
