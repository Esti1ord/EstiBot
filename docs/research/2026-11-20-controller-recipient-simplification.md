# Reply protocol failures and recipient simplification

Baseline: `0165b52`. The user requested diagnosis of recent reply-step failures,
especially unnecessary boundaries. Unrelated local-model transport edits remain
untouched; this change does not switch providers.

## Evidence

On 2026-11-20, persistent counters with interaction IDs showed 26 rejected rounds
across 19 requests: 23 duplicate-recipient conflicts, one invalid focus reference
and two missing-plan errors. These count rejections, not failed requests. Actual
sent notices included five protocol failures and two missing-plan failures.
Both afternoon missing-plan failures first spent the shared repair on a recipient
conflict before later emitting a body without an accepted plan.

Four fully retained consecutive recent failures each had two successful model
responses containing complete single planning calls. The nested recipient was
valid; the top-level copy was blank or an object serialized into a string. All
eight submissions were rejected as recipient conflicts. This is local protocol
validation, not HTTP failure or empty provider output, so transport fallback does
not activate. No private chats, prompts, identifiers or arguments are copied here.

## Boundary review

| Boundary | Decision |
| --- | --- |
| Repeat recipient in two different shapes | Remove; redundant and responsible for observed failures |
| Current-group member, quote and mention validation | Retain; prevents wrong-person/cross-group delivery |
| Separate plan/body | Retain here; owns participation/recipient and expression handoff; a separate simplification candidate |
| Prose accompanying tools | Retained traces show five planning and one reading rejection; candidate for later simplification with clear execution semantics |
| Reading invalidates plan; one return to reading | Existing constraint, not the latest fault; unchanged |
| Shared repair/round/time/token limits | Retain spending bounds; remove redundant failure before increasing retries |
| Source revocation, real-at obligation, optional-name gate | Retain their distinct privacy and behavior responsibilities |

## Change and checks

`SocialController.schemas()` removes the inherited top-level recipient property.
`choose()` uses only the already validated nested recipient; a repeated retired
field is inert and cannot override it or rescue invalid nested data. Quote and
mentions remain independent. No new model, normalizer, state machine or setting.
Policy/repair text describes this single source. Archived study classes retain
their old schema, conflict check and feedback in the study module only, preserving
frozen experiments without adding a production branch. No historical fixture,
score or negative evidence is rewritten.

136 tests passed: controller protocol recovery, social planning, plan repair,
expression, base controller and study runner. Invented cases reproduce blank,
conflicting and serialized retired fields; verify zero-repair completion, actual
dispatched schemas, quote/@ independence, invalid/self/foreign targets and one
mocked runtime send. Initial checks exposed a wrong invented quote expectation
and historical-study drift; both were corrected without changing frozen evidence.
No private chat replay or synthetic QQ send. These tests establish protocol
behavior, not conversational accuracy.

Rollback is a scoped revert and idle restart. Preserve unrelated local model
configuration and group data. Commit and activation results are recorded below.

Implementation commit: `2c9cf39`. Combined verification with the subsequent
long-reply presentation change passed 313 targeted tests; no failed test was
skipped. Activation is shared with that presentation deployment.

Activated with `b615e50` on 2026-11-20 after an idle queue check. The new service
invocation was connected, online and receiving heartbeats, with zero startup
error lines. Other protocol constraints remain as described above.
