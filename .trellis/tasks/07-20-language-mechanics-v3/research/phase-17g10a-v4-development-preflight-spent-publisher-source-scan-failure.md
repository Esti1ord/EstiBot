# Phase-17G10A V4 development preflight spent-publisher source-scan failure

## Event and conclusion

During early Phase-17G10 preflight drafting, the main session attempted to locate Git-index related-scope
implementation with an over-broad repository-directory search:

```text
rg -n "index_v|parse.*index|TREE extension|related scope|related_scope" qq_hermes_bridge tests
```

That command opened/scanned and printed one match from the permanently spent fixture publisher source
`qq_hermes_bridge/language_mechanics_v4_fixture_publication.py`. The reported match was at line 410 and referenced
`parse_index` / `RELATED_SOURCE_PATHS`.

Opening or scanning that spent publisher source violates the standing boundary that the fixture publisher must never be
opened, imported, called or rerun after its lifecycle was spent. This standalone record retains the violation rather
than treating the search result as harmless discovery.

The event is a verification allowlist/scope failure. It is not a current publisher/evaluator/Git-index source
implementation defect, fixed-data exposure or development transaction failure. No spent publisher was imported or
called, no fixed input was read, and no receipt/result/failure artifact was written.

## Exact event scope and operation counts

```text
offending command class = directory-scoped text search
searched directory roots = qq_hermes_bridge + tests
spent fixture publisher source matches printed = 1
spent fixture publisher source open/scan count = at least 1
spent fixture publisher imports = 0
spent fixture publisher calls = 0
spent fixture publisher executions/reruns = 0

current development publisher calls = 0
current fixture publisher calls = 0
fixed manifest reads = 0
fixed development reads = 0
fixed selection reads = 0
fixed final reads = 0
fixed receipt/result/failure writes = 0 / 0 / 0
```

The `at least 1` scan count is deliberate. The observable violation proves one spent source was opened/scanned and one
matching line was emitted; this record does not infer hidden filesystem implementation details or claim an exact lower-
level read-call count.

## Violated capability boundary

The spent fixture publisher is historical executable evidence whose lifecycle is permanently closed. Its source is not
a discovery index, reference implementation or reusable helper catalog. The prohibition covers:

```text
path discovery directed at the spent publisher
source open/read/scan/search
module import or dynamic loading
function/class lookup
publisher call or rerun
historical artifact reader execution
copying behavior into a current owner from newly observed output
```

The broad `rg` violated the source open/read/scan portion even though import, call and execution remained zero. A
read-only command can still cross a capability boundary; lack of mutation does not make the access authorized.

## Evidence contamination decision

The emitted spent-source match must not be used as Phase-17G10 preflight evidence. In particular, G10 must not rely on
the observed line, its surrounding implementation, identifiers discovered only through that output, or any inferred
related-scope behavior as proof of current Git-index ownership or correctness.

```text
spent-source search output admitted into G10 evidence = false
spent-source search output admitted into implementation design = false
spent-source search output admitted into allowlist construction = false
spent-source search output admitted into preflight claims = false
```

The high-level fact that the accidental match mentioned `parse_index` / `RELATED_SOURCE_PATHS` is retained only to make
the failure reproducible and auditable. It does not authorize another open, contextual read, comparison or historical
implementation analysis.

## Root cause

The search pattern targeted a legitimate topic, but its path scope was a pair of package/test directories rather than a
closed list of authorized files. Directory-level search allowed the command to cross from current Git-index discovery
into a permanently spent owner without a capability check before file open.

The failure mechanism was therefore:

```text
topic-oriented regex
  + directory roots
  + no explicit per-file allowlist
  -> spent source opened before result filtering
```

Filtering output after `rg` runs would not repair the violation because the forbidden file has already been opened.
Likewise, excluding the filename only after a first broad discovery pass is too late.

## Corrected Phase-17G10 verification allowlist

All further G10 drafting and preflight verification must start from an explicit positive file list. Directory-level
`rg`, `find`, recursive import discovery and package-wide source scans are forbidden.

The Git-index owner may be accessed only through the already-known exact path:

```text
qq_hermes_bridge/language_mechanics_v3_git_index.py
```

or through an exact pre-existing Git object identity whose owner/path binding is already known. The verifier must not
rediscover that owner by scanning package directories, following references from spent code or importing packages to
enumerate modules.

Permitted query shape:

```text
command declares every input file before execution
every declared file has a current G10 evidence role
no directory root is passed as a search target
no shell glob can expand to unreviewed files
no import is used for source discovery
no spent publisher or historical reader path is declared
```

If another file appears necessary, its exact path and authorization role must be established from committed current
protocol/context evidence before access. It must not be discovered by broad search.

## Required preflight disclosure

Every Phase-17G10 preflight draft and eventual independent check must disclose this session's nonzero spent-source scan:

```text
session spent fixture publisher source open/scan = at least 1
session spent fixture publisher import/call/execution = 0 / 0 / 0
search output admitted as preflight evidence = false
fixed data reads caused by event = 0
fixed writes caused by event = 0
```

No later clean allowlist run may reset this historical counter to zero or claim the session never accessed spent
source. Later phases may report both the retained violation and their own post-correction zero-access interval, but the
two must remain distinct.

## Privacy, fixed-data and transaction boundary

```text
raw chat or private identifiers observed = 0
prompt/search evidence/URLs/secrets observed = 0
fixed manifest/development/selection/final content observed = 0
receipt/result/failure artifacts created = 0 / 0 / 0
development publication transaction attempts = 0
fixture publication transaction attempts = 0
future partition operations = 0
```

The command exposed one source-code match only. It did not expose fixed fixture leaves, mechanics results, chat content,
private identifiers or model output. This limits the event's impact but does not erase the spent-source capability
violation.

## Rollback and containment

There is no fixed transaction or artifact rollback because none began. Containment is procedural:

1. stop all directory-level source discovery for G10;
2. do not reopen the spent fixture publisher to inspect or confirm the matching line;
3. do not import, call or rerun any spent publisher or historical reader;
4. exclude the accidental search output from preflight evidence and design claims;
5. retain this standalone failure record and its nonzero session counter;
6. continue only with an explicit positive file allowlist.

No source, test, context or spec change is authorized by this failure. No current implementation needs correction.

## Retry authorization and next gate

Because the event caused no fixed read, publisher transaction or artifact write, committing this failure record permits
Phase-17G10 drafting to continue under the corrected strict allowlist. It does not authorize fixed access or execution.

The next G10 drafting interval must satisfy:

```text
exact files declared before every source query
directory-level rg/find/import discovery = 0
spent publisher/historical reader opens = 0 in corrected interval
Git-index owner access = exact known path or exact known Git object only
spent-source output reused as evidence = 0
fixed manifest/development/selection/final reads = 0
publisher calls and receipt/result/failure writes = 0
```

Any further spent-source/historical-reader access requires another standalone failure record and stops preflight
progression. Any need for fixed input requires a later committed authorization; it cannot be inferred from this record.

```text
implementation finding = false
verification allowlist/scope correction required = true
G10 strict-allowlist drafting after this record commit = authorized
fixed development access = unauthorized
publisher execution = unauthorized
future access = unauthorized
```

## Named documentation checks

This record phase permits only:

```text
git diff --no-index --check /dev/null \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g10a-v4-development-preflight-spent-publisher-source-scan-failure.md
named Markdown fence-parity check over this document
git status --short
```

Do not reopen the spent publisher. Do not run source search, pytest, pycompile, import, publisher, fixed reader, artifact
regression, Trellis context validation or source/test/context/spec modification in this record phase.

Named results:

```text
untracked document whitespace diagnostics = empty, pass
Markdown fence parity = 26 fences, even, pass
status inspection = pass
spent publisher reopened during record phase = false
source/test/context/spec changes in record phase = 0 / 0 / 0 / 0
pytest/pycompile/import/publisher/fixed/Trellis validation = not run, as required
```
