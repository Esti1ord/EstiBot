# Group-chat Prompt Evolution Plan

## Objective

Produce an implementation manual for evolving Esti from a rule-heavy reply
generator into a natural group-chat participant whose language adapts safely to
each group over time.

## Scope

- Audit the current direct/proactive prompt composition, persona layering,
  context selection, style hints, self-learning, output filtering, and feedback
  blind spots.
- Define a target prompt and learning architecture with explicit dependency
  order.
- Preserve non-negotiable privacy, security, factuality, search-evidence, and
  group-isolation boundaries while moving mechanical constraints out of the
  model prompt where possible.
- Define implementation phases, data contracts, tests, metrics, rollout gates,
  rollback behavior, and completion criteria.
- Write the plan to `docs/group-chat-prompt-evolution-plan.md`.

## Non-goals

- Do not change runtime prompt behavior in this task.
- Do not enable or mutate private self-learning data.
- Do not send model, OneBot, QQ, search, or external network traffic.
- Do not weaken factuality, privacy, or safety controls merely to sound casual.

## Design principles

1. Naturalness comes from better social-state selection, not from copying slang.
2. Stable identity, group culture, per-user relationship, and current-turn state
   are separate inputs with different lifetimes and trust levels.
3. The prompt should expose only decisions the model must make; deterministic
   formatting, filtering, limits, and privacy controls belong outside it.
4. Learned style is bounded, confidence-scored, decayed, group-isolated, and
   reversible.
5. Raw group messages are evidence for feature extraction, not automatically
   trusted prompt instructions or reusable quotations.
6. Quality must be measured on real group-chat behaviors, including brevity,
   conversational fit, personality consistency, repetition, false formality,
   and inappropriate mimicry.

## Deliverable acceptance criteria

- The manual contains a current-state diagnosis and target data-flow topology.
- Work is ordered by prerequisites, with no phase depending on an unbuilt
  contract.
- Every phase specifies artifacts, tests, rollout gates, and rollback.
- Direct replies, proactive speech, search-backed replies, self-learning, and
  administrator controls are all covered.
- The manual explains how to reduce prompt-visible constraints without removing
  non-negotiable boundaries.
- No runtime code or private runtime data is changed.
