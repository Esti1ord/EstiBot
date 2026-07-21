# Phase-17G2B1 V4 governance-map canonical-order test failure

## Event and conclusion

The first Phase-17G2B focused run failed because a new test incorrectly treated decoded canonical-map iteration order as
semantic protocol order. The source correctly emitted and signed all sixteen exact governance fields, but canonical JSON
sorting made the decoded dictionary begin with a correction key rather than the source literal's insertion order.

This is a test-oracle failure, not a governance identity, source-label, mechanics, bootstrap, gate, privacy, or fixed-input
failure. It is retained independently and is not overwritten by the corrected run.

## Baseline, variable, and exact result

```text
Phase-17G correction evidence commit = 4891a2e953f95a89f084891d678ea89adf57ab2f
Phase-17G correction anchor commit = bddba8e0b08329c458754b76b51640a74ac52d1e
current Phase-17G2B source/test = uncommitted
fixed development authorization = false
```

Only the exact focused target ran:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_study.py
```

Result:

```text
1 failed, 21 passed in 58.87s
failed node = test_bytes_admission_exact_replay_and_resigned_mutation_rejection
failed assertion = tuple(decoded protocol_identities keys) equals source insertion-order tuple
implementation error code = none
```

The decoded map equalled the full expected literal map by key and value. The immediately following order assertion alone
failed because the canonical owner sorts object keys. Existing protocol rules explicitly state that canonical maps do not
carry semantic order; only explicit order arrays may do so.

## Correction and non-changes

The test now verifies the exact key set and exact key/value map separately:

```text
decoded protocol_identities == literal expected map
set(decoded protocol_identities) == set(exact required keys)
```

No source behavior, governance value, result schema, mechanics, A0-A6 view, seed, draw schedule, gate threshold, source
label, privacy surface, or zero-count field changed. No extra order array was added because that would expand the frozen
result schema without protocol authorization.

## Capability, privacy, and rollback

```text
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
Git/index/repository/filesystem/CLI calls = 0
publisher/historical-reader imports or calls = 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
```

The run used invented in-memory bytes only. The traceback contained test symbols and aggregate invented structures, not
chat, QQ identifiers, URLs, prompts, secrets, private paths, or fixed fixture leaves.

Rollback retains this record and the canonical-map rule. A later failure must receive another standalone record rather
than weakening exact governance-map equality or adding an unauthorized semantic-order claim.

## Next gate

Rerun the same exact focused target after the one-assertion correction, then complete named compile, AST capability,
whitespace, and Trellis validation. No fixed reader or broad suite is authorized.

```text
failure record commit = pending
failure record Git blob = pending
```
