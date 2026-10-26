# Offline conversation social plan C

## 1. Scope / trigger

C adds a single social action and typed addressee to B's request-local plan.
It has no runtime import, environment flag, enrollment or sending hook. Only
invented offline comparisons are authorized here. The old social-action shadows,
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
