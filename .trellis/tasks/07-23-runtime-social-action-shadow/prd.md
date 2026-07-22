# Runtime Social-Action ReplyBrief Shadow

## Context

Phase-01 connected A4 and revised role-only A5 to a default-off runtime Shadow
without changing production routing. A5 already emits a typed `reply_act` and
`addressee`, but the runtime proactive `conversation_state` path still emits a
generic `ReplyMode.PROACTIVE` brief for every permitted proactive insertion.
Therefore the participation controller and the language realization layer are
not yet connected through the protocol's explicit social-action stage.

Baseline implementation commit:

```text
a18ef623ebf68f2e91674d7e3760bfdc32ec7a63
```

## Goal

Add a second, independently gated runtime Shadow that evaluates social-action
projection only on fixed A5-speak windows. Compare the existing generic
proactive `ReplyBrief` with a participation-derived treatment `ReplyBrief`
without changing prompt construction, generation, search, queueing, or sending.

## Hypothesis

Given an upstream A5 `speak` decision, projecting its existing `reply_act` and
`addressee` into `ReplyBrief` will distinguish answer, banter, comfort,
acknowledgement, and generic proactive actions that the current runtime collapses
into `ReplyMode.PROACTIVE`. The projection should also produce internally
consistent stance/detail combinations while preserving facts, continuity,
social risk, confidence, topic, and participation.

This phase tests structured mechanics only. It does not claim that users prefer
the treatment language because no second prompt or model output is generated.

## Single Changed Variable

- Upstream participation is fixed: only observations where revised role-only A5
  says `speak` are eligible.
- Control: the current deterministic proactive `ReplyBrief` generated from the
  same bounded candidate with insertion enabled.
- Treatment: replace only the social-action projection (`mode`, `addressee`, and
  the canonical stance/detail pair implied by mode). Preserve all other brief
  fields exactly.
- A5 silence creates no treatment brief and is counted as ineligible.
- Current production heuristic is retained only as a fixed observation stratum;
  it remains the sole production routing owner.

## Canonical Treatment Mapping

| Reply mode | Stance | Detail |
|---|---|---|
| `answer` | `direct` | `short_explanation` for technical questions, otherwise `one_sentence` |
| `acknowledge` | `neutral` | `fragment` |
| `banter` | `playful` | `fragment` |
| `comfort` | `empathetic` | `one_sentence` |
| `clarify` | `tentative` | `one_sentence` |
| `disagree` | `direct` | `one_sentence` |
| `proactive` | `neutral` | `one_sentence` |

The mapping is a frozen implementation contract for this phase. Tests and
Shadow observations must not tune it.

## Runtime Data Flow

```text
existing participation Shadow observation
  -> fixed A5 speak gate
  -> existing candidate + shared participation snapshot + A5 decision
  -> current proactive ConversationInput / ReplyBrief control
  -> social-action projection treatment
  -> aggregate-only control/treatment comparison

existing production proactive object
  -> unchanged handler / queue / prompt / model / search / send path
```

## Requirements

1. Add a focused `social_action_shadow.py` owner. Do not place projection tables
   or aggregates in `runtime.py` or the offline study modules.
2. Reuse the candidate, shared snapshot, and A5 decision already produced by the
   participation Shadow. Do not build a second participation snapshot or execute
   a second A4/A5 decision pair.
3. Add an explicitly enabled social-action Shadow gate. It may run only when the
   participation Shadow is active for the same allowlisted group.
4. Derive the control through the existing pure `conversation_state` owner. Do
   not log a per-window `conversation_state` record.
5. Apply the exact frozen treatment mapping above and preserve `topic`,
   `fact_mode`, `continuity`, `social_risk`, `confidence`, and reasons from the
   control brief byte-for-byte/equality.
6. Skip A5-silence windows and record only a fixed aggregate reason.
7. Store/export only fixed aggregate fields: observations, errors, eligibility,
   production-speak stratum, control/treatment mode distributions, changed-field
   counts, exact-match counts, role/action consistency, and bounded latency.
8. Never persist or expose message text, topic text, speaker aliases, source
   identifiers, group identifiers, URLs, prompts, replies, or exception details.
9. Any projection, callback, clock, aggregation, admin, or metrics failure must
   fail open for both the participation Shadow and the unchanged production path.
10. Do not call model, prompt renderer, search, OCR, OneBot/QQ, filesystem
    persistence, network, subprocess, or a second language-generation path.
11. Expose aggregate status through authenticated admin state and dependency-free
    Prometheus metrics without group labels.
12. Provide deterministic reset behavior and authored replay tests covering
    answer, banter, comfort, generic proactive, and A5-silence cases.

## Privacy and Authorization

- Default is disabled.
- Enabling social-action Shadow does not broaden the Phase-01 group opt-in list.
- No real-group setting, private `.env`, service restart, or data collection is
  authorized by this task.
- No raw disagreement review store is created.
- Existing group consent requirements remain unchanged.

## Acceptance Criteria

- Disabled paths do not inspect candidate text beyond work already performed by
  the participation Shadow and do not construct a control brief.
- Eligible observations reuse the exact candidate/snapshot/A5 objects from
  Phase-01 and execute no additional participation decision.
- The control remains generic proactive and the treatment follows the frozen
  mode/stance/detail/addressee mapping on deterministic authored cases.
- All non-social-action fields remain equal between control and treatment.
- Runtime tests prove malicious returns and exceptions cannot alter the original
  production proactive object or trigger model/search/send work.
- Admin and metrics privacy tests reject content/identifier sentinels.
- Focused and adjacent tests pass; repository-wide failures are reported
  honestly and independently attributed.
- A new implementation record and a separate independent-check record capture
  commands, results, limitations, rollback, and exact commit points.

## Explicit Non-Goals

- No prompt or visible reply changes.
- No generated-language naturalness claim.
- No A5 production sending gate.
- No recent-rejection detector or probability calibration.
- No new style learning, member mimicry, or long-term profile variable.
- No repair or reopening of Phase-15 frozen language-realization evidence.

## Next Gate

Only after this structured social-action layer is mechanically stable may a new
phase test its effect on prompt realization. That later phase must freeze
participation and social action, compare language only, and obtain independently
governed human evidence before any visible rollout.
