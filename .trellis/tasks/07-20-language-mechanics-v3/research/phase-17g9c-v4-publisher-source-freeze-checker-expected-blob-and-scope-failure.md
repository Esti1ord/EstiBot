# Phase-17G9C V4 publisher source-freeze checker expected-blob and scope failure

## Event and conclusion

The corrected Phase-17G9 publisher source-freeze retry installed the same exact four values authorized by committed
Phase-17G8E. Focused pytest, named pycompile, the two-file AST/import/capability scan and the corrected
ownership/dataflow checker all passed. Exact four-replacement byte comparison also passed, and both the reconstructed
source and working source had Git blob `99bc5312cfd22708f5ee57fe76eac182ea5114dd`.

The freeze checker then failed because its separate expected-blob oracle had been manually completed incorrectly. The
available failure message reports the erroneous expected prefix as `99bc531bbc...`; the complete wrong 40-hex value is
not available and is deliberately not guessed. The correct full identity had already been derived from exact
replacement bytes and observed in both reconstructed and working files.

The same verification draft also treated a repository-global dirty diff as if it were the publisher source-freeze
scope. The worktree already contains a user-owned modification to
`.trellis/tasks/07-13-implement-group-chat-prompt-evolution/task.json`. That path is unrelated to the publisher freeze,
must be preserved, must not be staged, and must not make a publisher-scoped source-only candidate fail.

This is a checker expected-value oracle plus verification-scope failure. It is not a publisher source, focused-test,
lifecycle, ownership/dataflow, API, transaction, filesystem-conservation, privacy or future-capability finding. The
freeze remained uncommitted and was rolled back exactly. No source/test semantic change is authorized or required.

## Baseline and exact identities

```text
corrected test-only implementation commit = c722786a224f6557f52f015e05fc16d43ec6b5e1
accepted publisher source Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
accepted lifecycle-aware focused-test Git blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
Phase-17G8E corrected implementation anchor commit = 0bef976eadf0599dd2c99e56a85255fb53f2a479

Phase-17G9B checker-failure record commit = f9869fc42ba9101972379972ddcd66b6734ab300
Phase-17G9B checker-failure record Git blob = f5bfb00d7d43f3efa786246db380c7506af12e55

uncommitted attempted corrected frozen source blob = 99bc5312cfd22708f5ee57fe76eac182ea5114dd
reported erroneous manually completed expected prefix = 99bc531bbc...
complete erroneous expected value = unavailable, not inferred
worktree test blob during attempt = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
source-freeze commit = absent
FIXED_DEVELOPMENT_AUTHORIZED = false
```

The accepted rollback pair remains `e6e28b... / cae6de...`. Old G8 tuple identities, pre-correction test blob
`69bd3e...`, first attempted source blob `144a938...` and the erroneous `99bc531bbc...` prefix are forbidden as final
corrected freeze identities.

## Exact attempted source diff

The uncommitted publisher source changed one file and exactly four value expressions:

```text
PUBLISHER_IMPLEMENTATION_COMMIT
  "0" * 40 -> "c722786a224f6557f52f015e05fc16d43ec6b5e1"

PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB
  "0" * 40 -> "e6e28b4971611b0e4d131c8423a4ef82fac2d9c6"

PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB
  "0" * 40 -> "cae6de0a9ff6c910e2443cf00f9dc178b53493a8"

PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  "0" * 40 -> "0bef976eadf0599dd2c99e56a85255fb53f2a479"
```

`FIXED_DEVELOPMENT_AUTHORIZED` remained exact built-in `False`. No other source assignment, API, governance map,
evaluator identity, event, receipt/failure schema, operation count, filesystem seam, CLI branch, import, comment or
formatting changed.

## Completed positive checks before failure

Exact focused target:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_development_publication.py
34 passed in 0.40s
```

Completed named checks:

```text
named pycompile = pass, publisher source
named AST/import/capability scan = pass, publisher source + focused test, 2 / 2 files
corrected private-call ownership/dataflow = pass, 14 / 14 temporary-rooted
real public publisher call ownership = pass, 2 / 2 bounded non-fixed call sites
exact four-replacement byte cmp = pass
reconstructed source Git blob = 99bc5312cfd22708f5ee57fe76eac182ea5114dd
working frozen source Git blob = 99bc5312cfd22708f5ee57fe76eac182ea5114dd
reconstructed/working blob equality = pass
FIXED_DEVELOPMENT_AUTHORIZED = exact built-in False
real fixed publisher/fixed reads = 0 / 0
```

The corrected G9B checker therefore resolved the earlier `intended` false positive. It traced function-local paths
from `tmp_path`, validated all 14 private calls by owner and argument origin, and validated both real public call sites
as bounded non-fixed cases. No hard-coded private-call count or bare-name trust was used as the safety oracle.

## Checker expected-blob failure

The exact replacement reconstruction and byte comparison were already authoritative:

```text
accepted source bytes + exact four replacements
  -> reconstructed bytes
  -> Git blob 99bc5312cfd22708f5ee57fe76eac182ea5114dd

working frozen source bytes
  -> Git blob 99bc5312cfd22708f5ee57fe76eac182ea5114dd

cmp reconstructed working-source = equal
```

After those checks passed, a separate assertion compared the correct actual blob to a manually transcribed/completed
expected value whose reported prefix was `99bc531bbc...`. That oracle was not derived from the reconstructed bytes and
contradicted the already-matching actual identities.

The failure is therefore not evidence of source drift. A human- or agent-completed hash literal must never outrank the
hash computed from exact reviewed bytes. Because only the erroneous prefix is available, this record does not invent a
complete wrong value for presentation symmetry.

## Commands not reached after checker stop

The verification sequence stopped at the erroneous expected-blob assertion. The following later steps did not complete:

```text
explicit old G8 tuple rejection assertions = not completed
explicit attempted 144a938... rejection assertions = not completed
source-freeze final diff/scope check = not completed
Trellis implement/check context validation = not completed
```

These items remain mandatory for the next retry. They are not recorded as pass in this phase.

## Verification-scope failure

The repository worktree was already dirty outside the active publisher task. In particular:

```text
user-owned existing modified path
  = .trellis/tasks/07-13-implement-group-chat-prompt-evolution/task.json

publisher freeze relationship
  = unrelated, excluded from candidate and preserved
```

A global `git diff` or whole-worktree-clean assertion answers the wrong question. It can observe unrelated user work,
but it cannot classify that work as part of the publisher freeze. Requiring a globally clean tree would either block a
valid isolated change or pressure the workflow to stage, revert or commit a user-owned file, all of which are outside
authorization.

The safety property is instead:

```text
publisher source-freeze candidate tracked paths = exact publisher source only
publisher focused-test changes in candidate = 0
publisher research/context/spec changes in candidate = 0
unrelated user-owned paths staged in candidate = 0
unrelated dirty worktree paths preserved = all
```

## Corrected expected-blob oracle

The retry must derive expected identity from reviewed bytes, never from manual hash completion:

1. load accepted publisher source bytes from exact blob `e6e28b...`;
2. apply the four exact, unique, unambiguous replacements authorized by G8E;
3. write the reconstructed bytes only to an invented temporary comparison file or pipeline;
4. use byte `cmp` against the current frozen publisher source;
5. compute Git blob identities independently from reconstructed bytes and working source bytes;
6. require both computed values to equal the already recorded correct full identity
   `99bc5312cfd22708f5ee57fe76eac182ea5114dd`;
7. reject any manually completed, abbreviated, uppercase, environment-provided or mutable expected hash.

This is a dual assertion:

```text
reconstructed bytes == working frozen source bytes
computed reconstructed blob == computed working blob == recorded full 99bc5312...
```

The recorded full identity acts as an independent reviewed constant only after the byte-derived values exist. It is not
constructed from a prefix and does not replace byte equality.

## Corrected publisher-scoped diff and candidate boundary

The retry verifier must separate worktree observability from the source-only candidate:

1. inspect the exact publisher source diff and prove only the four authorized value expressions changed;
2. explicitly inspect the publisher focused test, current freeze records, implement/check context and relevant spec
   paths and prove they are unchanged during the source-only freeze;
3. before commit, stage only
   `qq_hermes_bridge/language_mechanics_v4_development_publication.py`;
4. verify the staged candidate path list is exactly that one publisher source path;
5. verify staged diff semantics are exactly four replacements and exact `False` is unchanged;
6. verify the staged candidate excludes
   `.trellis/tasks/07-13-implement-group-chat-prompt-evolution/task.json` and every other unrelated dirty path;
7. leave all unrelated worktree changes unstaged and untouched.

Equivalent explicit boundary:

```text
working-tree global status = informational only
publisher-related scoped diff = normative pre-stage check
staged path set = normative source-only commit boundary
unrelated user changes = may remain dirty, must remain unstaged
```

The verifier must not use `git add -A`, a global clean-tree requirement or a global diff path count as the publisher
freeze acceptance condition.

## Privacy, capability and zero-operation evidence

```text
real fixed public publisher calls = 0
fixed Path construction = 0
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition locator/path/stat/open/read/hash/decode/evaluate/import = 0
fixture publisher/artifact regression imports or calls = 0 / 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
source/test changes caused by checker failure = 0 / 0
source-freeze commit created = false
```

The focused run used invented aggregate bytes and pytest temporary directories only. This record contains aggregate Git
identities and path-scope metadata, not fixture leaves, chat, QQ identifiers, nicknames, prompts, URLs, secrets, private
paths, search evidence or model output.

## Rollback and unchanged implementation boundary

The exact four uncommitted values were reversed without a commit. Required and observed rollback state:

```text
publisher source Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
focused-test Git blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
publisher four implementation identities = four exact zero expressions
FIXED_DEVELOPMENT_AUTHORIZED = False
publisher source/test worktree diff from HEAD = empty
```

Do not change source/test semantics, alter the correct full blob identity to fit the wrong prefix, remove user work to
satisfy a global-clean assertion or weaken source-only staged-path verification. The failure requires only corrected
checker constants and scope.

## Retry authorization and next gate

After this standalone failure record is committed, the same exact four-value source freeze may be retried:

```text
PUBLISHER_IMPLEMENTATION_COMMIT
  -> c722786a224f6557f52f015e05fc16d43ec6b5e1

PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB
  -> e6e28b4971611b0e4d131c8423a4ef82fac2d9c6

PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB
  -> cae6de0a9ff6c910e2443cf00f9dc178b53493a8

PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  -> 0bef976eadf0599dd2c99e56a85255fb53f2a479
```

The retry must rerun or complete:

```text
focused publisher pytest and named pycompile
AST/import/capability scan, 2 / 2
ownership/dataflow private 14 / 14 and public 2 / 2
exact replacement byte cmp and independently computed dual blob equality
full correct recorded blob comparison to 99bc5312cfd22708f5ee57fe76eac182ea5114dd
old G8 tuple and attempted 144a938... rejection assertions
publisher-scoped unstaged diff and exact one-source staged-candidate checks
Trellis implement/check context validation
```

If these checks pass, create the source-only freeze commit while leaving all unrelated dirty paths unstaged. Then create
the separate final freeze record and independent check required by G8E. Any real source/test or scope defect requires a
new standalone record before implementation decisions.

```text
corrected freeze implementation finding = false
checker expected-blob oracle correction required = true
checker verification-scope correction required = true
same exact four-value freeze retry after this record commit = authorized
publisher source/test semantic changes = unauthorized
fixed development execution = unauthorized
```

## Named documentation and rollback checks

This failure-record phase permits only:

```text
git diff --no-index --check /dev/null \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g9c-v4-publisher-source-freeze-checker-expected-blob-and-scope-failure.md
git diff --check -- exact G9C document and rollback source
named rollback source/test blob assertions
named four-placeholder + exact-False assertions
named Markdown fence-parity check
```

No pytest, pycompile, import, source/test/context/spec edit, publisher, artifact regression, fixed artifact command,
staging or commit runs in this record phase.

Named results:

```text
G9C untracked whitespace diagnostics = empty, pass
G9C Markdown fence parity = 34 fences, even, pass
named document/rollback diff whitespace check = pass
publisher source/test rollback blobs = e6e28b... / cae6de..., pass
publisher source/test worktree modifications = 0 / 0
publisher placeholder/authorization state = four zeros + exact false, pass
unrelated 07-13 task.json modification = observed and preserved, not part of candidate
test/context/spec changes in this record phase = 0 / 0 / 0
pytest/pycompile/import/publisher/fixed/Trellis/staging in this record phase = not run, as required
```
