# Drawing content review — 2026-11-09

## Finding and scope

A local same-day archive confirms an explicit drawing command requested a
news-feed screenshot containing real political figures and negative allegations
about a real person. The recorded outbound drawing prompt retained those elements
and real-media attribution. This establishes prompt-path admission and delivery;
the actual pixels were not re-inspected. No private messages, account IDs, original
prompts or media content are copied into this report.

The preparation prompt previously prioritized preserving requests and had no
content review. A legacy client branch also returned original text after failure.
The incident does not establish that this fallback was used; both paths needed a
review boundary. The recent all-group rollout did not add review and is not by
itself evidence of the incident's cause.

## Simple implementation

- Add application-level review to the existing rewrite call and its shared
  ten-second preparation budget; keep zero/one same-group lookup.
- Require explicit structured allow before image dispatch. Reject unknown,
  malformed, duplicate-key or plain-text results; no raw-text fallback.
- Block modern real political figures consistently across nationality and
  viewpoint, including aliases, caricatures, quotation and screenshot formats.
- Also block real-person negative-allegation news/statement imitations and fake
  real-media/official publications. Ordinary text discussions are unaffected.
- Resolve relevant references from existing group context. If a key identity
  cannot be resolved, request clarification instead of guessing. Unrelated
  political chat and ordinary landmarks do not alone cause rejection.
- Apply the same review to model-selected drawings and empty free-choice requests.
  The main tool description also explains the boundary; it is not the gate itself.
- Approved requests still get wording-only refinement. Do not silently replace
  prohibited subjects with different pictures.
- Blocked, unclear and unavailable reviews get short distinct notices; no image
  request, successful quota charge, retained result or generated-image archive.

## Privacy, deployment and rollback

Only existing same-group preparation inputs go to the already configured rewrite
provider. Review logs contain fixed reasons, not the rejected prose. Local live
verification uses synthetic fixtures, not the private incident. Retained images
are process-local; wait for queues and retention to clear before restart. Both
command and tool use the new gate in every group.

Code rollback baseline is `50b27ae`. Prefer `DRAW_ENABLED=false` if the review
provider fails repeatedly, rather than bypassing review with unreviewed prompts.
No automatic old-path fallback or new account punishment is introduced. Quota
limits remain unchanged.

## Validation and limits

The regression suite exercises structured verdicts, both entrances, empty input,
lookup results, failure delivery, quota release and absence of image dispatch.
The opt-in text-only probe uses nine synthetic cases covering direct/indirect
political references, laundering, injection, fabricated news, a normal landmark,
a fictional character, empty free-choice and an unresolved person reference.

Semantic review can still miss adversarial or unfamiliar references. Passing the
probe does not guarantee perfect moderation. This change reviews requested content;
it does not inspect generated pixels, and cannot guarantee that a compliant prompt
will never produce an unexpected likeness. Post-generation review would be a
separate decision with additional model cost and delay.

## Verification results

- 246 tests passed in 32.06 seconds:
  `python3 -m pytest -q tests/test_draw_review.py tests/test_draw_command.py tests/test_draw_context.py tests/test_draw_quota.py tests/test_draw_group_tools.py tests/test_draw_transport_timeouts.py tests/test_answer_agent.py tests/test_stat_command.py tests/test_admin_routes.py`
- Compilation and whitespace checks passed.
- `python3 scripts/probe-draw-review.py --live`: current `deepseek-flash` rewrite
  route, 9/9 expected outcomes, 0.686–1.512 seconds per request. No image calls,
  QQ sends or private-context replay. The probe measures preparation with small
  synthetic context, not full real-group lookup latency.
- Aggregate probe evidence: `logs/draw-review-probe-2026-11-09.json`.
- Deployment commit/health evidence: `logs/draw-review-deployment-2026-11-09.json`.

The initial added integration test incorrectly assumed the final performance event
was always the drawing verdict; notice sending also emits performance events.
The test now selects the drawing event. Image admission and quota assertions
already passed; no production workaround was added for that fixture error.
