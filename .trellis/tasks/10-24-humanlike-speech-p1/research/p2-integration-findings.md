# P2 preparation: existing seams and unresolved delivery contract

Read-only preparation while P1 full regression runs. No P2 code changes are
included in the P1 implementation commit.

## Existing seams

- answer_agent.run owns all requests, round_limit, deadline, token/context budgets,
  understanding_pending, participation_decided, finish instructions and controls.
- Understanding submissions are processed before delivery controls, must be alone,
  and return field errors for revision. New pre-participation reads invalidate
  understanding and register request-local o IDs.
- Runtime generate_direct_agent_reply builds the immutable targets and image
  directory, captures the group deletion epoch, and passes Understanding with an
  available callback comparing that epoch. The same callback/catalogs must bind
  SpeechIntent; no second context snapshot or source registry is needed.
- native_chat.parse_turn owns the raw argument-size bound; update it in P2 so
  submit_speech_intent uses its declared 8000 characters.
- Runtime health already exposes direct_answer_agent, direct_reply_actions and
  direct_turn_understanding. Add the new default-off switch's active prerequisites
  there. Existing user modifications in runtime.py and .env.example must be
  retained and excluded from phase commits.

## Proposed ordering and invalidation

The new stage belongs after successful understanding and before controls/body.
During its pending state only its submission schema is exposed. Invalidate point
state whenever the preceding understanding is revised or made pending by a read.
Tool observations must reach both owners using the same o identifier; no duplicate
observation labeling. Returning after source revocation must suppress both draft
and delivery, including revocation during a model/tool await.

Append an accepted point as local state feedback for the next participation/body
request; do not mutate the caller's message list or promote the proposal into
system authority. Context budget checks apply to feedback too. Clear best_partial
when a prior interpretation/point changes. A missing point must not fall through
to legacy body, budget wrapup or truncation fallback.

Disabled calls should preserve request order, schemas, prompts, result and passive
logs. New stage diagnostics use only fixed stage/error/count fields. Existing
explicit sensitive reply traces remain separate; no raw proposal in new metrics.

## Required clarification before delivery integration

Plan P2-4 unconditionally requires no-point silence. The same plan section 11
forbids changing the real-at response obligation; reply_actions already rejects
skip_reply for such turns. A user question is pending: preserve obligation by
asking the model to resubmit a usable point within existing budgets, then use
existing failure behavior if exhausted; ordinary candidates still silence on
false. Do not silently choose the opposite interpretation or extend budgets.

## Later P3/P6 observations, not changes

The current non-direct route uses proactive eligibility and later revalidation.
The direct optional route also requires addressed_to_me, including consistency
with understanding. An entry lottery alone cannot guarantee an ordinary
non-invitation reaches and completes content-driven speech. P3 needs an explicit,
mode-local resolution consistent with the plan's unchanged old paths/contracts;
never claim a useful trigger expansion based only on lottery unit tests.

P6 also needs selected test-group scope and human criteria. The plan's proposed
global switches alone cannot express a single-group treatment for intent; choose
an existing per-group control or an explicit phase-local scope before deployment.
No real corpus replay to a provider is authorized by the local P0 corpus approval.
