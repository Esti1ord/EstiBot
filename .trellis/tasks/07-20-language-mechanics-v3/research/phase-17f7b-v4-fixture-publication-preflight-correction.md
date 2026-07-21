# Phase-17F7B V4 fixture publication preflight correction

## Correction decision

Phase-17F7A retained a pre-receipt source-label orchestration failure. This correction authorizes one replacement
preflight commit because the original command created no receipt, artifact, result or failure and never called the pure
renderer.

The commit that contains this record and the corresponding appended Phase-17F7 section is the only authorized source
label. The exact full value must be copied from a separate `git rev-parse HEAD` command after commit; reconstructing a
full hash from a short prefix is forbidden.

## Preconditions

```text
publisher frozen source = f7c98c35bb42b3a9c2f470ad90a342c23e6e6cef
publisher frozen blob = db419076f508e0045b476d5e33a67f77dcdf019e
publisher test blob = d6e1ceadeeae8a6032ca930286fb197d0f4fb073
original preflight = retired
original receipt/artifact count = 0
replacement transaction count authorized = 1
retry after replacement = false
```

All Phase-17F7 source/index, stable-directory, target-absence, privacy and output requirements remain unchanged. The
replacement commit must be `HEAD`, must be the last change of the Phase-17F7 path, and must retain the exact reconstructed
publisher blob and unchanged test.

## Exact operational rule

Run target-absence and `git status` checks, then obtain the full source label in a separate command. Only after visually
matching that returned value to `HEAD`, issue the fixed publisher command once with that exact literal.

No shell-inferred expansion, force, retry, overwrite, alternate root or fault hook is authorized. Any source/index/output
failure after this correction is terminal pending a new lifecycle audit. Any durable receipt makes the publisher source
spent regardless of success or failure.

## Privacy and next gate

This correction contains aggregate identities only and authorizes no evaluator access. After the command, retain a
standalone Phase-17F8 result or failure record and never invoke the publisher again.

```text
replacement preflight commit = pending
fixed command = authorized only after correction commit
development evaluator = unauthorized
selection/final evaluator access = unauthorized
```
