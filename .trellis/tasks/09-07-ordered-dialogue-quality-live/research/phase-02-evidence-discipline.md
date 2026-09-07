# Phase 02: evidence discipline for local conversation

## Goal, baseline and variable

Baseline: 156796f, current-turn focus deployed. Existing social_v2 fact policy
is emitted mainly for searched/uncertain branches. Local conversation can still
turn a member assertion, previous bot answer or uncertain recognition into an
unqualified fact; repeated user corrections can elicit repeated agreement.

The single variable is a trusted evidence-discipline unit shared by all three
compilers and both routes, including the local branch. Existing source sections,
focus, ReplyBrief, retrieval confidence, OCR/provider routing and model stay fixed.
This is a generation input repair, not a new factual verifier or semantic score.

## Implementation and conditions

An exact-type immutable ResponseDiscipline opt-in carries only fixed booleans,
never runtime prose. Its evidence rule distinguishes statements from external
truth, prior bot output from independent support, guesses/jokes from commitments,
and visible observations from recognition guesses. A correction should update
only what its support establishes, not invert every prior assertion reflexively.
Ordinary stable knowledge remains answerable; do not add blanket disclaimers.

Independent default-off switch uses the existing enabled identity deployment
scope and excludes active compiler Shadow/rollback. No extra provider call,
retry, output rewriting, learning update, decision change or data persistence.
The unit is retained in trusted policy, while all source content remains untrusted.

## Verification, rollback and limitations

User authorized direct rollout without separate offline effects tests. Compile
changed files, smoke six pure compiler routes and verify real process flags,
bridge health and OneBot status. No artificial QQ message, raw chat in records,
sealed fixtures, or model probe. Add invented rollback/trust regressions, with
execution status explicitly recorded. Disable the evidence switch and restart
to restore the prior prompt while keeping focus and identity.

Input presence and health do not prove factual accuracy. Natural-flow evidence
must determine whether automatic agreement or fabricated precision decreased.
This checkpoint does not establish a truth oracle or authorize changing OCR.

## Results

Implemented fixed `ResponseDiscipline` and optional propagation through all
compilers and both routes. Syntax compilation and six pure compiler-route
configuration checks passed: exactly one evidence rule, unchanged silence count,
zero provider/send calls. Invented regressions were added and syntax-checked,
not executed as a separate pytest phase.

Private evidence switch enabled; service restart succeeded. Running process
flags showed identity, focus and evidence true, later stages false. Bridge health
and OneBot online/good passed. No generated reply quality result is inferred.
Prior focus checkpoint: 156796f. Exact evidence commit recorded by the next phase.
