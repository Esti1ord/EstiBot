# Phase 02 Social-Action Shadow Checkpoint Completion

## Checkpoint

Implementation commit:

```text
98a979d135c26e54370a1a50a35e634835c0e62c
```

Baseline checkpoint:

```text
3ba0688c7e8286bc3903c693c771a1c0f204b1dc
```

This checkpoint adds the protocol's second structured runtime stage. On exact
revised-role-only A5-speak observations, it compares the current generic
proactive `ReplyBrief` with a treatment that projects A5 mode/addressee and the
frozen stance/detail mapping. It reuses the exact upstream candidate, snapshot
and A5 object and does not recompute participation.

## Behavior boundary

- Production proactive routing remains unchanged.
- The treatment brief never reaches prompt construction or model generation.
- Search, queue, OCR and OneBot sending are unchanged and uncalled by the new
  owner.
- Both participation and social-action Shadows remain disabled by default.
- No private `.env`, service, real-group opt-in or real-chat data was changed.

## Retained evidence

- final focused suite: `97 passed`;
- final adjacent suite: `180 passed in 18.70s` on the main-session rerun;
- independent repository run before the final narrow technical-question fix:
  `2782 passed, 1 skipped, 18 failed in 394.17s`;
- all 18 failures were independently classified as existing language-mechanics
  or package-wide subprocess-independence failures unrelated to this phase;
- compilation, Trellis validation and diff checks passed;
- 21 authored task tests cover exact object reuse, all mode/addressee mappings,
  A5 silence, protected fields, aggregate/reset behavior, privacy and fail-open.

The authored replay retained one helper-to-proactive role/action inconsistency.
This is negative mechanics evidence from the current A5 reply-act derivation,
not a reason to tune the frozen mapping after seeing results.

## Rollback

- Immediate operational rollback: keep or set
  `SOCIAL_ACTION_SHADOW_ENABLED=false`.
- Source rollback: revert
  `98a979d135c26e54370a1a50a35e634835c0e62c`.
- Phase-01 participation Shadow can remain present independently.
- No database, persisted aggregate or schema migration requires cleanup.

## Pause and next gate

Work pauses here for user review. A later phase may study language realization
only by freezing participation and social action first, keeping treatment output
non-sending, and using a new standalone research record. This checkpoint does
not authorize visible treatment prompts, A5 production routing, or claims of
human-perceived naturalness improvement.
