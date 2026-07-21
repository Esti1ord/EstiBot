# Phase-17F7A V4 fixture preflight source-label execution failure

## Failure decision

The first command issued after the Phase-17F7 preflight was rejected before receipt creation:

```text
actual preflight HEAD = c4d713b211f2f7fb05340094b564cd97f96e0118
supplied source label = c4d713b58e62e336e7a8cd35116fb79227290a88
publisher status = fixture_v4_publication:source
process exit = 2
receipt created = false
fixed artifact created = false
render called = false by source-before-output ordering
```

The supplied value had the correct lowercase-40 shape but was not repository `HEAD`. The source admission gate therefore
failed closed before Git-index projection, target construction, receipt creation or pure fixture rendering.

## Cause

The command was assembled with an inferred full hash from the short commit prefix instead of copying the exact
`git rev-parse HEAD` result returned immediately before execution. This is an orchestration error, not a publisher
state-machine or fixture-content failure.

## Scope and retained evidence

The attempted CLI shape was otherwise exact:

```text
--publish --source-commit <40-lowercase-hex>
```

No output/root/path/partition/seed/retry/force/overwrite option was used. The command did not read predecessor future
partitions and did not publish manifest, development, selection, final, receipt, result or failure files.

All seven fixed targets were checked after the failure and remain absent. User-owned task drafts and report files remain
outside this research change.

## Privacy and claims

The only visible diagnostic was the fixed content-free source code. No path, errno, exception text, fixture literal,
candidate, chat, QQ identifier, prompt, URL, secret or private input was emitted. No mechanics, model, human-preference,
runtime or production claim is available from this failure.

## Retry and rollback boundary

This preflight authorization is not reused. The failed source label is permanently ineligible. Because no durable
receipt or fixed target exists, the publisher source itself is not spent by a publication transaction, but any further
attempt requires:

1. this failure record committed independently;
2. a new standalone preflight correction/authorization;
3. a new commit that changes the fixed Phase-17F7 preflight path and becomes exact `HEAD`;
4. an exact copied full hash, not an inferred expansion;
5. renewed target-absence and clean-related-scope checks.

No command may be issued before those steps. If the renewed command reaches durable receipt, success or failure is
terminal and no retry is allowed.

## Next gate

Create a standalone Phase-17F7B preflight correction and update the Phase-17F7 record in the same new authorization
commit so the verifier binds that exact HEAD. The correction may authorize one replacement attempt solely because the
first attempt failed before receipt, render and fixed-target creation.

```text
original preflight source label = failed and retired
fixed receipt/artifacts = absent
replacement preflight = unauthorized until correction commit
fixed command = forbidden until replacement preflight
development evaluator = unauthorized
selection/final evaluator access = unauthorized
```
