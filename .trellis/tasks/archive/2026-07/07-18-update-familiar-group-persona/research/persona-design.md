# Familiar-group Persona Design Record

## Goal, hypothesis, and scope

The goal is to test whether a group-local administrator preference can make
Esti feel less neutral and service-like without changing global prompt logic.
The hypothesis is that a short positive role description plus an explicit
de-escalation boundary is sufficient for the target familiar-friend setting.
Only the newly registered group's persona is in scope.

## Baseline and changed variable

The baseline is the registration placeholder: follow recent context naturally
and treat persona as a weak constraint. The only changed variable is the target
group's persona text. Base identity, typed `ReplyBrief`, social compiler,
naturalness guard, model routing, and generation settings remain fixed.

## Design decisions

- Describe the desired social role positively: familiar friend, direct,
  opinionated, concise, and able to join a joke.
- Separate friendly banter from explicit attacks so ordinary teasing does not
  automatically become hostility.
- Permit a single contextual retort focused on the statement's logic or posture.
- Add a clear stopping condition instead of asking the model to remain globally
  neutral or restrained.
- Preserve a mode switch for serious help, factual questions, and genuine low
  mood so playful style does not contaminate high-value replies.

## Privacy, safety, observability, and rollback

The text contains no group identifier, member identity, raw chat, URL, secret,
or prompt boundary token. Existing bridge hard invariants and persona
neutralization remain authoritative. Rollback is restoring the previous generic
placeholder file; no service restart or schema migration is required because
the persona is loaded from disk for prompt construction.

## Verification plan

- Validate the exact text with `PersonaService` using an isolated temporary
  group directory.
- Verify the target group's prompt contains the updated preference and the base
  persona is unchanged.
- Run focused persona and multi-group tests plus `git diff --check`.

## Results

- The exact persona bytes passed `PersonaService` validation in isolated
  storage and remained valid UTF-8, non-empty, private, and below 8 KB.
- Synthetic prompt isolation confirmed that the target group receives the
  preference, a comparison group does not, and both retain the unchanged base
  identity.
- The focused persona, multi-group, and social-compiler suite passed: 63 tests.
- Trellis context validation and `git diff --check` passed.
- No service restart was needed.
- The non-sensitive task record commit is `119e406`; the private group persona
  remains intentionally untracked. Its rollback is restoring the registration
  placeholder, while the task-record rollback point is `119e406^`.

## Known limitation and next gate

This change does not alter the typed stance currently used by `ReplyBrief`, so
compiler guidance may still soften model behavior. Live chat quality should be
observed before considering a separate, explicitly scoped sharp-playful stance
experiment. That later experiment must not be bundled into this task.
