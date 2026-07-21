# Phase-17F6B1 V4 publisher source-freeze verifier check failure

## Failure decision

The independent Phase-17F6 publisher check retained one material focused-test failure before the final correction:

```text
2 failed, 18 passed in 3.52s
```

This was an invented temporary-repository check. It did not execute the fixed publication command, create a repository
fixture artifact, or read any retired v1/v2/v3 future partition.

## Goal, hypothesis, and scope

The new verifier tests were intended to prove that a synthetic repository containing an implementation commit,
documentation anchor, and exact four-constant publisher freeze is accepted, while malformed Git-index framing is
normalized to `fixture_v4_publication:index`.

The hypothesis failed for two implementation reasons:

1. the source-freeze verifier searched the implementation blob for a complete placeholder assignment that also
   appeared as a byte literal inside the verifier itself, so the required occurrence count was greater than one;
2. the generic stable-file reader required mode `0644` for every file, but Git legitimately created its private index
   as mode `0664` under the test umask. The index is not a published evidence artifact and must not inherit the artifact
   mode contract.

## Baseline, variables, feature groups, and conditions

- Baseline: the uncommitted Phase-17F6 publisher plus the first independent-check corrections.
- Variable 1: exact implementation-to-freeze source reconstruction.
- Variable 2: stable no-follow Git-index reading.
- Positive condition: a clean synthetic Git repository with one bounded `TREE` extension.
- Hostile condition: a malformed or semantically mismatched index must still return only the fixed index code.
- Fixed repository condition: unexecuted; publisher identities remained pending in the real repository.

## Correction

- Placeholder assignments are now assembled from split byte fragments and constant names. The full assignment exists
  exactly once only at the real top-level constant, so the verifier can prove four and only four replacements.
- The stable file reader now accepts an explicit mode policy. Receipt/artifact/result/failure reads retain exact `0644`;
  Git-index reads require regular, single-link, bounded bytes but accept the repository-controlled non-executable mode.
- The malformed-index test now changes a real synthetic `TREE` signature and recomputes the outer SHA-1 checksum, so
  the failure exercises extension framing rather than only a short-file header error.

No schema, event order, target path, pure fixture byte, authorization claim, or fixed artifact identity changed.

## Privacy, safety, observability, and rollback

- All repositories and bytes were invented under pytest temporary roots.
- No chat content, QQ identifier, prompt, URL, secret, private path, source-bank literal, or search evidence was stored.
- No model, runtime, search, OCR, OneBot/QQ, network, thread, or fixed publisher command ran.
- The retained diagnostic contains only aggregate pytest counts and fixed implementation categories.
- Before commit, rollback is removal of this verifier correction and record. After commit, retain the failed run and
  supersede it only with a new versioned implementation if another semantic defect is found.

## Verification after correction

Exact command:

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v4_fixture_publication.py
```

Corrected result:

```text
20 passed in 3.37s
```

## Exact commit or rollback point

```text
failure record commit = pending
failure record blob = pending
publisher correction commit = pending
```

## Known limitations and next gate

This correction proves only the invented source-freeze and Git-index verifier behavior. It does not authorize the four
constant freeze, fixed preflight, fixed publication transaction, development evaluator, selection, or final access.
