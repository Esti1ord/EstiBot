# Phase-17F7 V4 fixture fixed-publication preflight

## Preflight decision

This document authorizes exactly one V4 fixture fixed-publication transaction after the commit that first creates this
record. That commit itself is the only authorized lowercase 40-hex source label and must be repository `HEAD` when the
command starts.

```text
authorized source label = the exact commit that first creates this Phase-17F7 record
authorized transaction count = 1
retry authorized = false
force/overwrite/recovery authorized = false
```

No fixed command has run while drafting or validating this preflight.

## Frozen source identities

```text
fixture pure-owner source freeze = 04c1ba05279816104f626438de072675e5c0d13a
fixture pure-owner frozen blob = 66dfbb4ecb3dec5aebd6e856ffb8593577d358a6
publisher implementation commit = 004edf11602c03b5ab6c44d117fc4235f7465ca1
publisher implementation owner blob = 04c7bd41839056fd356a3c2627af8f44c9f133f1
publisher frozen test blob = d6e1ceadeeae8a6032ca930286fb197d0f4fb073
publisher implementation anchor = c245ef033c9faf94b5dbe61ac1ea94527007b03a
publisher source freeze = f7c98c35bb42b3a9c2f470ad90a342c23e6e6cef
publisher frozen source blob = db419076f508e0045b476d5e33a67f77dcdf019e
publisher source-freeze record = 1ab9826
```

The frozen publisher reconstructs exactly from the implementation blob by four constant substitutions. The test blob
is unchanged. `FIXED_PUBLICATION_AUTHORIZED=False` remains a false evidence claim, not a runtime toggle.

## Source and index admission

The fixed command must fail before receipt creation unless all of the following hold:

- CLI source equals repository `HEAD` and the commit that first creates this record;
- fixture source freeze, publisher implementation and publisher anchor are ancestors;
- pure owner and publisher blobs match the frozen identities above;
- the publisher test at `HEAD` equals the implementation test blob;
- the publisher at `HEAD` is exactly the four-constant reconstruction;
- every related source path has an exact clean Git-index projection;
- index framing is v2/v3 with zero or one bounded opaque `TREE` extension;
- no related unstaged or staged drift exists.

Unrelated user task drafts, prompt-adaptation research and report files are outside the related source allowlist and are
not staged by this preflight.

## Fixed target absence

Immediately before this preflight commit, all required targets are absent:

```text
tests/fixtures/language_mechanics_v4_manifest.json = absent
tests/fixtures/language_mechanics_v4_development.json = absent
tests/fixtures/language_mechanics_v4_selection.json = absent
tests/fixtures/language_mechanics_v4_final.json = absent
tests/fixtures/language_mechanics_v4_fixture_receipt.jsonl = absent
tests/fixtures/language_mechanics_v4_fixture_result.json = absent
tests/fixtures/language_mechanics_v4_fixture_failure.json = absent
```

The command must recheck absence through one stable no-follow directory descriptor. Any existing target blocks the
transaction before receipt and render.

## Positive allowlist before authorization

```text
focused publisher tests = 20 passed
publisher/test py_compile = passed
historical publisher diff = one source file, four substitutions
publisher test blob unchanged = true
Trellis implement/check = 86 / 86
fixed target absence = true
```

No broad pytest root, historical artifact reader, predecessor future reader or fixed valid command is part of the
preflight verification.

## Exact authorized command shape

After this document is committed, substitute its exact full commit hash literally and execute once:

```text
./venv/bin/python -m qq_hermes_bridge.language_mechanics_v4_fixture_publication \
  --publish --source-commit <exact Phase-17F7 preflight commit>
```

No output/root/path/partition/seed/retry/force/overwrite argument, alternate working tree, fault hook or helper entry is
authorized.

## Expected retained outcome

Exactly one of these outcomes must be retained:

```text
success:
  11-event receipt ending result_committed
  manifest + development + selection + final + result present
  failure absent

failure:
  durable receipt prefix when sequence zero succeeded
  content-free failure when result remains absent and failure creation succeeds
  no deletion, overwrite or retry
```

Any result-visible failure remains spent and cannot create a mutually exclusive failure artifact. Any pre-receipt source,
index or output failure leaves no receipt and still blocks retry under this authorization until independently audited.

## Privacy and claims

The transaction publishes only invented offline V4 fixture bytes and aggregate identities. Receipt/result/failure may
not expose fixture literals, candidate text, chat, QQ identifiers, prompts, URLs, secrets, private paths or exception
text. The transaction proves fixture identity and publication mechanics only; it does not prove language effects, model
generation quality, human preference, runtime behavior or production improvement.

Selection/final are authored fixture partitions published as sealed research inputs. This transaction does not authorize
their mechanics readers or any development/selection/final evaluator.

## Post-command gate

After the single command, create a standalone Phase-17F8 result or execution-failure record and an artifact-only
regression owner. Never invoke the publisher again. Development evaluator work remains unauthorized until fixture
lifecycle completion audit.

```text
preflight commit = pending
fixed transaction = authorized only after this commit
retry = forbidden
development evaluator = unauthorized
selection/final evaluator access = unauthorized
```

## Superseding pre-receipt correction

The first authorization commit `c4d713b211f2f7fb05340094b564cd97f96e0118` is retired by Phase-17F7A because an
incorrect inferred source label was rejected with `fixture_v4_publication:source` before receipt, render or any fixed
target. It is never reused.

The commit that adds this section together with Phase-17F7B becomes the only replacement authorization. Exactly one
replacement command may copy that commit's full `git rev-parse HEAD` value verbatim. This is not a post-receipt retry:
all fixed targets remain absent and the publisher transaction count remains zero. Any outcome after the replacement
command is terminal.
