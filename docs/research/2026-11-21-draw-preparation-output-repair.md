# Drawing preparation output repair — 2026-11-21

## Evidence and scope

Three recent production drawing preparations returned HTTP 200 with exactly
700 completion tokens, then failed review parsing without reaching image
creation. Historical records do not retain their raw output or finish reason;
truncation is strongly indicated, not retrospectively proven. The request builder
hardcoded a 700-token ceiling and discarded the parsed turn truncation flag.

## Implementation

- Raise preparation max_tokens from 700 to 4096, on both possible turns.
- Request JSON object output using the existing compatible chat endpoint.
- Reject finish_reason=length before consuming preparation content. Preserve the
  fixed prompt_truncated stage in runtime stats and normalized usage diagnostics;
  classify this response as invalid rather than successful.
- Preserve the 30-second shared preparation deadline, content review, original
  scene requirements, 8000-character body cap, single lookup, single image
  attempt, per-group ownership and daily quota semantics. No repair retries or
  partial-output recovery are added.

## Validation

- Drawing transport, context, review, quota, group tools and execution-grounding
  tests: 165 passed (15.31 seconds).
- Model usage, image diagnostics and runtime-stat tests: 83 passed (0.48 seconds).
- Changed Python modules compile; git diff --check passes.
- Text-only live checks use invented scenes on the configured rewrite route,
  no private history, image generation or QQ sends. Probe usage is intercepted
  locally so it does not contaminate production statistics.
- Ordinary request: 31 output tokens, 2.72 seconds. Detailed repeated-panel
  request: 328 tokens, 7.60 seconds. A poster with distinct literal text:
  671 tokens, 13.65 seconds, all required lines preserved.
- Final above-old-limit check with context/tools offered: 1046 output tokens,
  20.68 seconds, all required literal lines preserved, one text call and zero
  image/QQ calls. This verifies JSON-mode compatibility on the deployed route.

## Boundaries and rollback

Only the drawing transport, fixed diagnostic enum, regression tests and this
contract change. No credentials, raw chat, private prompts or provider output
are included. Existing unrelated working-tree changes are excluded from commit.
Rollback by reverting this repair commit and restarting an idle bridge. This
removes a measured low output ceiling; it cannot guarantee supplier availability
or completion of arbitrarily long requests within the existing deadline.
