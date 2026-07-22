# Phase 03 Pre-Implementation Freeze

## Purpose

This record freezes the role-to-action reconciliation variable before runtime
implementation or challenge execution. It prevents post-hoc repair of only the
known Phase-02 `helper/proactive` mismatch.

## Frozen Baseline

- Phase-01 participation checkpoint: `3ba0688`.
- Phase-02 social-action checkpoint: `417dd6e`.
- Phase-02 A5 participation, role resolver, reply-act resolver, addressee, and
  `ReplyBrief` projection remain unchanged.

## Frozen Variable

Control is the exact Phase-02 treatment action. Treatment applies one immediate
role constraint:

| Role | Rule |
|---|---|
| `helper` | force `answer` |
| `banter_peer` | force `banter` |
| `companion` | force `comfort` |
| `observer` | emit no eligible action treatment |
| `unclear` | preserve the exact current action and brief |

When a non-observer action changes, only `mode`, `stance`, and `detail` may
change. Stance/detail must come from the already frozen Phase-02 realization
owner, including technical-question detail. Addressee and every non-action field
are protected.

## Independent Challenge

The machine-readable challenge is frozen at:

```text
tests/fixtures/role_action_reconciliation_challenge.json
```

It deliberately covers:

- aligned and discordant actions for helper, banter-peer, and companion;
- discordant actions other than the already observed helper/proactive pair;
- multiple observer inputs that all produce no eligible action;
- multiple unclear inputs that must remain exact, including actions the Phase-02
  diagnostic did not classify as consistent;
- technical and non-technical helper remapping;
- preservation of non-canonical stance/detail when the unclear rule says to
  preserve rather than normalize.

The fixture must not be edited in response to implementation results. A genuine
fixture defect must be recorded as negative evidence and reviewed as a new
protocol change, not silently repaired in this phase.

## Evaluation Outputs

Mechanics evidence:

- challenge cases passed / failed;
- control inconsistency count and treatment inconsistency count;
- outcome counts: `unchanged`, `remapped`, `no_eligible_action`;
- changed fields and protected-field violations;
- fixed-role and mode distributions;
- observer and unclear behavior;
- bounded latency and fail-open errors.

No generated text is produced, so this phase cannot claim naturalness,
appropriateness, acceptance, or user preference improvement.

## Runtime Boundary

- default off and dependent on both earlier Shadow stages;
- same existing group allowlist, with no new authorization surface;
- transient exact-object callback only;
- aggregate-only admin and Prometheus state;
- no persistence, raw review buffer, message/ID labels, prompt, model, search,
  queue, or send path;
- failures may reduce observation coverage but cannot alter production behavior.

## Stop / Rollback Gate

Stop and retain negative evidence if the implementation needs to change A5
participation, recompute Phase-02 state, modify protected fields, inspect content
inside Phase-03, or route a treatment toward production. Operational rollback is
the Phase-03 enable flag; source rollback is the later implementation commit.
