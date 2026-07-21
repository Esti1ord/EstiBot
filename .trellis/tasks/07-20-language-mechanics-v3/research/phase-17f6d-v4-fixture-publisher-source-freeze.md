# Phase-17F6D V4 fixture publisher source freeze

## Freeze conclusion

The corrected V4 fixture publisher provenance is frozen by a constants-only commit:

```text
publisher source-freeze commit = f7c98c35bb42b3a9c2f470ad90a342c23e6e6cef
publisher frozen source blob = db419076f508e0045b476d5e33a67f77dcdf019e
unchanged publisher test blob = d6e1ceadeeae8a6032ca930286fb197d0f4fb073
publisher implementation commit = 004edf11602c03b5ab6c44d117fc4235f7465ca1
publisher implementation owner blob = 04c7bd41839056fd356a3c2627af8f44c9f133f1
publisher documentation anchor = c245ef033c9faf94b5dbe61ac1ea94527007b03a
```

`FIXED_PUBLICATION_AUTHORIZED` remains exact `False`. The fixed command was not executed and no fixed V4 fixture target
was created.

## Goal, hypothesis and scope

### Goal

Bind the publisher source to the independently checked implementation and anchor without changing any publication
semantics, test, schema, path, event, error, result, failure or authorization claim.

### Hypothesis

If the source-freeze diff is exactly the four preregistered identity replacements, the unchanged focused suite passes,
and the frozen source reconstructs exactly from the historical implementation blob, then a later standalone Phase-17F7
preflight can authorize one exact HEAD source label without an additional code toggle.

### Scope

Changed only:

```text
qq_hermes_bridge/language_mechanics_v4_fixture_publication.py
```

No test, protocol, pure owner, fixed artifact, dataset, runtime, model, search or QQ path changed.

## Exact diff

The historical diff from implementation commit `004edf1...` is:

```text
changed paths = 1
insertions = 4
deletions = 4
test changes = 0
```

The only replacements are:

```text
PUBLISHER_IMPLEMENTATION_COMMIT
PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB
PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB
PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
```

Unchanged:

- `FIXED_PUBLICATION_AUTHORIZED=False`;
- exact CLI `--publish --source-commit <40-lowercase-hex>`;
- 11-event receipt order and ten-code error order;
- stable component-opened directory descriptor and inode-bound read-back;
- source/index reconstruction and Phase-17F7 preflight-HEAD binding;
- receipt intent/published equality and result/failure byte binding;
- no-replace, no-retry and result/failure exclusivity;
- test file and all fixed-target absence.

## Post-freeze verification

Exact positive allowlist result:

```text
focused publisher tests = 20 passed in 3.53s
named py_compile = passed
historical source/test diff = one source file, four value substitutions
unchanged test blob = true
Trellis implement/check = 85 / 85
fixed V4 publication targets = absent
fixed command execution count = 0
```

The focused test is lifecycle-aware: it accepts pending or frozen source state, explicitly reconstructs both states,
requires the false evidence claim in both, and proves the frozen fixed entry reaches repository verification without
executing the real repository transaction.

## Capability and authorization boundary

The frozen publisher now has technical capability to validate an externally supplied source label. This is not
publication authorization. The only next authority is a separately committed Phase-17F7 preflight record whose commit:

- is repository `HEAD` and the exact CLI source label;
- is the last change of the fixed Phase-17F7 preflight path;
- retains the publisher blob as the exact four-constant reconstruction;
- retains the implementation test blob unchanged;
- has an exact clean related Git-index/worktree projection;
- confirms all seven fixed V4 fixture targets are absent;
- authorizes one transaction and no retry.

The fixed command must not run before that preflight commit.

## Privacy, safety and rollback

No predecessor future partition, real chat, QQ identifier, prompt, URL, secret, private path, fixture literal or search
evidence was read or recorded. Tests used invented temporary roots and repositories only. No model, runtime, network,
thread, OCR or OneBot/QQ call occurred.

After this committed freeze, do not amend or semantically patch the source in place. Any later source mismatch or
preflight failure must be retained. A semantic correction requires a new implementation version and anchor; fixed
publication cannot be retried under this source after receipt creation.

## Next gate

Create Phase-17F7 fixed-publication preflight as a standalone documentation commit. It may authorize exactly one fixed
command only after rechecking the frozen source/test identities, exact target absence, clean related projection and
positive allowlist. Do not create fixed artifacts while drafting or validating the preflight.

```text
publisher source freeze = complete
publisher source-freeze record commit = pending
fixed publication preflight = unauthorized until Phase-17F7 commit
fixed fixture transaction = unauthorized
development evaluator = unauthorized
selection/final = unauthorized
```
