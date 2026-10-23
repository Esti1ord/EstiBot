# P1: request-local speech intent and offline replay

## Authority and scope

Implement P1 of the 30772bd implementation plan and design, following the
user-approved P0 corpus in 16ae02e. The user requests continuing through all
planned improvements; each phase remains separately tested and committed.
P1 adds only an inert proposal owner and offline replay. Runtime wiring, new
switches, delivery decisions and native transport changes belong to P2 onward.

## Contract

- submit_speech_intent, MAX_ARGUMENT_CHARS=8000, strict object schema.
- Request-local targets, dynamic image and observation source catalogs, available
  callback, atomic submission, field-specific errors, source revocation checks.
- point <=160; evidence <=8 with ref <=80; unresolved <=4 of <=240 chars.
- A true point requires nonblank point, target and stance. answer/correct requires
  evidence or unresolved. A false point permits omitted/empty remaining payload
  fields. Anchor stays current, matching the unchanged understanding owner;
  widening understanding anchors is explicitly excluded by plan section 11.
- No semantic scoring, persistence, provider calls, archive/image/network access
  or QQ sends. POLICY covers content-first decisions and persona/memory sources.
- Offline replay validates supplied proposals against rendered fixture sources;
  no live mode or autonomous model transport. P2 will connect the actual loop.
- Use the approved corpus only locally; no external replay authorization inferred.
- Test before implementation; full suite, compilation and diff checks at stage end.

## Acceptance

- [x] Field/conditional/source validation, bounds, atomicity and revocation tested.
- [x] Offline fixture rendering never includes gold, preserves actual authors,
  and can expose only fixture observations with request-local identifiers.
- [x] 32-case offline source/render checks and invented proposal replay pass.
- [x] Full-suite failures classified without changing frozen research gates.
- [x] Independent research record and rollback commit.

## Known later questions

P6 group scope and human acceptance thresholds requested asynchronously. P2 must
reconcile no-point silence with the existing real-at response obligation before
live use. No such delivery decision is introduced by this pure P1 owner.
