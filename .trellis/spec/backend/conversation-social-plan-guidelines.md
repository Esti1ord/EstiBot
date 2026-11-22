# Offline conversation social plan C

## Current runtime override (2026-11-22)

See [Minimal reply plan](conversation-controller-guidelines.md#minimal-reply-plan-2026-11-22).
Action and addressee are optional; simple recipient strings and misplaced
delivery fields are compatible. The historical mandatory contracts below are
retained to interpret frozen studies, not to restore runtime restrictions.

## 1. Scope / trigger

C adds a single social action and typed addressee to B's request-local plan.
The original C checkpoint had no runtime import, environment flag, enrollment
or sending hook. Its original study uses invented offline comparisons. Later
explicit candidate wiring is documented in the continuation section below. The old social-action shadows,
A1/B source-attribution negatives, persona and language realization remain frozen.

## 2. Signatures

- `SocialController(Controller).choose(args, *, addressed_required, invitation_required)`
  returns the original `(Delivery, opt_out_minutes)` contract.
- `Controller(..., fixed_decision: str | None = None)` adds a host study seam.
  Runtime must leave it `None`. It never changes `Targets.reply_required`.
- `FrozenContent(point, focus_refs=("current",), unresolved=())` is immutable.
- `conversation_social_study.run(messages, *, targets, content, decision,
  candidate, complete, accept, repair, view_refs=(), available=...)`
  returns `(Answer, Controller)`, using the original `answer_agent.run` with no
  read tools, arrivals or executor. It does not send.
- `scripts/evaluate-conversation-social.py --output-dir NEW [--live]` prepares
  frozen invented inputs; only `--live` loads the configured official primary.
  Restore the caller's umask in `finally` on success, failure and cancellation;
  keeping study artifacts private must not change later storage operations.

## 3. Contracts

`turn_plan` preserves B's point/focus_refs/unresolved limits and adds:

- `action`: acknowledge, answer, supplement, correct, agree, disagree, empathize,
  banter, clarify or close; exactly one main action, no auxiliary/style variable.
- `addressee`: exactly `{kind: "person", ref: registered-person-key}` or
  `{kind: "group", ref: ""}`. Resolve through existing `Targets.resolve_control`.
  Account-label/legacy-handle aliases may be equivalent. Self/foreign people fail.
  If a root addressee is present, its resolved ID must match the plan.
- Quote and mention remain separate explicit delivery fields; choosing a person
  never implicitly quotes or mentions them. No content-driven routing vetoes.
- Validate the whole payload before committing either B or C state. Returning to
  reads clears action/addressee along with the old plan; B owns the one-return
  and shared-repair limits, deadline, token limits and final source checks.
- Fixed speak removes skip and invitation re-decision without inventing a real
  at signal. Fixed silence is zero-call host control after source checks; it is
  incompatible with real at. Study assignments are not human participation labels.
- Both arms freeze exact point/ref/unknown fields. This enforces plan equality,
  not factual preservation or social correctness of the generated body.
- Raw invented results stay in ignored local reports. Human evaluation fields
  start null. Model-declared action is hidden from blind reviewers; record the
  action they observe separately. Silent controls are not model-correct silence.

## 4. Validation / error matrix

| Condition | Outcome |
| --- | --- |
| Unknown action or person, malformed typed addressee | `social_action` / `social_addressee` |
| Conflicting root/plan recipient | `social_addressee_conflict`; no state commit |
| Changed fixed point, refs or unresolved | `study_content_changed` |
| Fixed silence and real at | Constructor error or `controller_fixed_real_at` before model |
| Study seam plus opportunity/name gate | `controller_fixed_gate_conflict` |
| Source revoked, including silent host control | `controller_source_changed` |
| Invalid/mixed/duplicate control calls | Original B shared repair; no read/send |

## 5. Good / base / bad cases

Good: a current author asks the bot to address another registered person; C may
choose that person while quoting an independently selected message.
Base: `fixed_decision=None` preserves existing B and legacy behavior.
Bad: count four zero-call host silence controls as four successful model decisions,
or infer naturalness from an accepted `empathize` label.

## 6. Required tests

`test_conversation_social_plan.py` covers atomic state, target identity, real at,
plan invalidation, fixed decisions, content equality and the existing loop.
`test_conversation_social_study_runner.py` covers fixture preflight, no-network dry
run, aggregate accounting, blank blind human fields and process-umask restoration. Existing B/runtime/view,
answer-agent and delivery suites verify compatibility. Use `scripts/verify-tests.py`
for same-invocation full-suite evidence; retain exact frozen failures and exit code.

## 7. Wrong versus correct

Wrong: set `reply_required=True` on all invented examples to prevent silence.
Correct: use the explicit host fixed-decision seam and keep platform metadata true.

Wrong: repair B's unresolved source-attribution failures while testing C actions.
Correct: preserve those negatives and require separate semantic review before
planning any visible experiment or independent attribution repair.

## C1: classified rejection feedback (offline)

### Scope / trigger

After the C checkpoint, C1 varies only the feedback after rejected control-tool
submissions. It must not change accepted plan syntax, participation, social
choices, facts, language rules, model routing or repair budgets.

### Signatures

- `Controller.repair_note(error: Exception) -> str` returns the original `REPAIR`
  verbatim. `answer_agent.run` calls it only in the control-submission catch path.
- `RepairController(SocialController).repair_note(error)` appends a static note
  for a recognized category. Original B/C do not instantiate this class; the
  later explicit scoped candidate can select it.
- Study `run(..., repair_feedback=False)` preserves B/C. `True` requires the C
  contract (`candidate=True`) and selects `RepairCandidate`.
- Evaluator `--study repair` selects new C1 fixtures and compares C with generic
  feedback against identical C with classified feedback; default `social` stays B/C.

### Contracts

Inspect exception class and exact allowlisted codes only. Never stringify an
exception, echo its JSON document, repair JSON automatically, strip mixed body
text to accept a call, or add a second retry. Successful calls have identical
schemas, materials, plan acceptance and body handling in both arms. Source
revocation, shared fuses, opt-out and delivery parsing remain with their owners.

The repair study separates natural cases, zero-call silence controls and explicit
synthetic first-turn faults. Both arms get the same rejected synthetic turn; it
consumes one loop round and one declared synthetic budget token, but no provider
request. Record synthetic turns and provider tokens separately. Do not report
injected errors as natural model failures or combine recovery rates with natural
completion rates. Review fields remain null and model action labels stay hidden.

### Validation / error matrix

| Rejection | Static feedback |
| --- | --- |
| JSONDecodeError | Single JSON object, valid brackets/quotes/commas |
| `controller_duplicate_key` | Do not repeat a key in one object |
| `controller_standalone` | One complete control call, no body/explanation/mixed calls |
| `study_content_changed` | Restore the exact host-fixed content/ref/unknown fields |
| `social_addressee_conflict` | Root and plan recipient must resolve to the same target |
| `social_action` | One schema-enumerated action string |
| Any other error or exception subclass with arbitrary text | Original generic feedback |

### Good / base / bad cases

Good: reject malformed input and explain its category within the existing repair.
Base: no error means identical C/C1 input and output handling.
Bad: silently remove an extra brace, auto-select a recipient, reset the repair
counter or treat a scripted injected failure as provider evidence.

### Tests required

`test_conversation_plan_repair.py`: six categories through the actual answer loop,
unchanged first-call schemas/materials, atomic rejection, one shared repair,
round exhaustion, revocation, raw-exception non-disclosure, disjoint fixtures,
zero-network preflight and separate synthetic/provider accounting. Existing C/B,
runner umask isolation, runtime/view, native-answer and delivery tests remain.

### Wrong versus correct

Wrong: `return str(error)` or another model call to diagnose the malformed plan.
Correct: select a short static message from trusted category codes and let the
same answering model use its remaining original repair opportunity.

## C2/D1 and scoped continuation

`ExpressionContextController(RepairController)` resolves the accepted plan's
source/person relationships. `DirectExpressionController` adds only post-plan
wording instructions. See `conversation-expression-guidelines.md` for ownership,
exact-source and release boundaries. Returning to reading or final-delta
redecision clears action/addressee along with the plan.

Study `run(..., expression_stage="", fixed_plan=None)` preserves the old defaults.
`context` or `language` requires `candidate=True, repair_feedback=True`.
`fixed_plan` requires fixed speech and is copied/validated through `choose`
before expression, so both arms can share action, recipient and content exactly.
It is not a human annotation or runtime-selected plan. New expression seams are
API-only; existing CLI `social` and `repair` studies keep their original cohorts.
The user authorized the existing 24 real scenes for offline official-provider
comparison on 2026-10-27. This specific consent is implemented by the separate
context-replay evaluator; see `conversation-context-replay-guidelines.md`.
It does not alter the invented-only inputs of the older social/repair CLI.
