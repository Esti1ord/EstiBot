# Dialogue memory context repair

## Goal and approved scope

Repair consumption of conversational memory in all joined groups, following the
user-approved order: mention parsing, quoted source retrieval and addressee,
natural correction recognition, context budgeting/structure, search identity.
This is an explicitly authorized production repair, not a new OCR experiment.

## Acceptance criteria

- Adjacent mention/question text survives; bare mentions remain ignored.
- Missing quotes use bounded read-only OneBot lookup, with group validation;
  unavailable quotes are not invented and quote authors are not automatic addressees.
- Natural challenges request re-evaluation, not automatic agreement or defensiveness.
- Current task, attributed recent turns and quotes outrank optional memories.
- External same-name people never establish group-member identity by similarity.
- Synthetic regressions pass; reload bridge without restarting NapCat; check health.

## Out of scope

No cognitive-management commands, memory schema migration, bulk deletion,
private/proactive replies, QQ test sends, model switch or search autonomy removal.
Preserve unrelated dirty changes. Use local/mocked fixtures, not private replay.

## Decision

Repair the existing input and prompt owners, not add a parallel memory subsystem.
Keep renderer assignment unchanged; improve shared rules/budgets for both paths.
Record results separately under research/ and retain a task-scoped rollback patch.
