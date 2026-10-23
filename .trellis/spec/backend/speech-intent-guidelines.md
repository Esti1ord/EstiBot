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
