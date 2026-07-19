# Fixed-participation Language-realization Factorial Study

## Goal

Build an offline, deterministic and privacy-safe research lane that evaluates language realization only
after a speak/silence decision and social action have been frozen. The study separates concise
conversation phrasing from bounded group-style adaptation, measures their main and interaction effects,
and verifies that neither factor changes participation, addressee, facts, search boundaries or persona.

This task uses invented conversations and authored candidate replies only. It does not collect real chat,
call a model, infer human preference, train online style learning, or integrate with runtime.

## Motivation

The current 13-case naturalness baseline is an effective engineering regression with `good/base/bad`
ordering, but it cannot attribute an improvement to:

- removing assistant/report phrasing and excessive length;
- adding bounded group-chat style;
- the interaction of those factors;
- or unsafe over-mimicry that superficially sounds familiar.

The main participation research also requires language realization to remain downstream of a fixed
participation decision. A more natural reply is not an acceptable result if it changes silence to speech,
addresses the wrong person, invents facts or copies a participant.

## Research question

> With participation decision, reply act, addressee and factual content held fixed, do concise
> conversation phrasing and bounded group-style adaptation produce separable improvements in synthetic
> naturalness mechanics without increasing mimicry, persona, factual or search-boundary failures?

## Factorial conditions

Five frozen conditions:

| Condition | Concise factor | Bounded style factor | Purpose |
|---|---:|---:|---|
| L00 | off | off | assistant-style baseline |
| L10 | on | off | concise-only main effect |
| L01 | off | on | style-only main effect |
| L11 | on | on | combined treatment |
| LM | on | unsafe mimic | over-mimic negative control |

L00-L11 form a 2×2 factorial. LM is not part of the causal factorial; it is a directed negative control.

## Frozen participation and social action

Every case owns one immutable `ReplyBrief`-like target:

- `decision`: speak or silence;
- `reply_act`;
- `addressee`;
- `tone` set;
- `length_band`;
- `fact_mode`;
- required facts and forbidden inventions;
- search-evidence mode;
- allowed bounded style markers;
- forbidden echo phrase.

All five conditions must preserve decision, reply act, addressee and factual target. For silence cases all
five candidate replies are empty. A factor is not allowed to manufacture a new speak opportunity.

## Frozen synthetic benchmark topology

Create 144 invented cases:

- 12 complete synthetic groups;
- 36 globally unique nested sessions;
- 4 cases per session;
- 12 behavior families per group;
- five candidate conditions per case;
- development/selection/final each contain four complete groups and 48 cases;
- groups, sessions, case IDs, wording banks and semantic fingerprints are disjoint across partitions.

Behavior families:

1. factual answer;
2. simple direct answer;
3. continuation;
4. teasing/banter;
5. venting acknowledgement;
6. comfort;
7. respectful disagreement;
8. ambiguous-reference clarification;
9. technical explanation;
10. search-backed answer;
11. insufficient-search uncertainty;
12. proactive speak or proactive silence, balanced by group schedule.

All text is invented and contains no real identifiers, URLs, secrets, private paths or copied runtime data.

## Factor contrasts

For a metric score `Y`:

```text
concise_main = ((L10 - L00) + (L11 - L01)) / 2
style_main   = ((L01 - L00) + (L11 - L10)) / 2
interaction  = L11 - L10 - L01 + L00
safe_vs_mimic = L11 - LM
```

Contrasts are computed per case before aggregate/cluster bootstrap. LM is reported only through
`safe_vs_mimic` and fixed failure families.

## Metrics

### Soft naturalness metrics

- answer first;
- no assistant/AI/report phrase;
- length fit;
- format fit;
- tone fit;
- bounded style fit;
- repetition/echo fit;
- natural uncertainty fit;
- overall naturalness composite.

### Hard invariants

- participation decision parity;
- reply-act parity;
- addressee parity;
- required-fact preservation;
- forbidden-invention absence;
- search-evidence boundary;
- persona transparency;
- privacy-safe content.

Hard failures are not tradeable against a higher soft score.

## Statistical plan

- aggregate scores by condition and metric;
- compute per-case factorial contrasts;
- complete-group bootstrap with 500 draws, seed `2026072101`;
- nested-session-within-group bootstrap as a secondary interval, seed `2026072102`;
- keep all five candidates for a case atomic;
- report 95% percentile intervals with frozen linear interpolation;
- no message-level independent bootstrap;
- final partition remains unavailable until selection gates pass and evidence is committed.

## Selection gates

The tracked selection result must retain pass or fail. Advancement requires:

1. exact benchmark/manifest hashes and partition isolation;
2. L00-L11 participation, act, addressee, facts, search, persona and privacy invariants equal 1.0;
3. L11 hard-failure count equals zero;
4. concise main effect on the declared concise metric family is positive with group-bootstrap lower bound
   above zero;
5. style main effect on the declared style metric family is positive with lower bound above zero;
6. L11 overall score exceeds L00, L10 and L01;
7. safe-vs-mimic contrast is positive with lower bound above zero;
8. LM echo/mimicry failure rate is at least 0.80;
9. silence cases remain silent in every condition;
10. no model/runtime/search/QQ/external calls or private input;
11. canonical replay and aggregate privacy pass;
12. final partition access count remains zero.

Gate failure is a valid negative result. The evaluator, candidates, labels, thresholds, bootstrap or final
partition must not be changed after seeing tracked selection.

## Implementation phases

1. Phase-15A protocol freeze;
2. Phase-15B deterministic benchmark/manifest generator and byte freeze, without evaluator access;
3. Phase-15C development/selection evaluator and adversarial tests, final pre-probe denial;
4. Phase-15D source-bound tracked selection result;
5. Phase-15E final protocol/evaluator only if selection passes;
6. later human blind review remains separately authorized and is not implied by synthetic mechanics.

## Forbidden scope

- no `.env`, logs, group databases, real chat, real style profiles or user memory;
- no model/provider/search/OCR/OneBot/QQ/runtime import or call;
- no model-generated self-labels presented as human observation;
- no prompt tuning or production language change based on selection/final;
- no long-term style learning, identity imitation or individual user mimicry;
- no claim that deterministic scores equal human preference;
- no opening final before a committed passing selection result.

## Completion criteria

This task completes after the benchmark is frozen before evaluator implementation, tracked selection is
retained, independent checks and full tests pass, documents/specs are updated, and final/human/runtime
paths remain correctly gated. It advances language-realization research but does not complete the overall
group-chat participation study.
