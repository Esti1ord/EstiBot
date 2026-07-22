# Phase-17G11AN V4 development frozen-test provenance Git execution-owner decision

## Decision

The committed pure extractor is frozen and remains unchanged. The next
component will be a separate Git metadata/read execution owner whose only
purpose is to prove an exact committed authorization chain, acquire the two
eligible Git blobs in evaluator-then-publisher order, and delegate the two
in-memory byte strings exactly once to the frozen pure owner.

```text
pure owner source/test freeze = passed
pure owner modification authority = false
Git execution-owner implementation authority = false while G11AN is draft
fixed test metadata/content authority = false
```

G11AN resolves implementation ambiguities left by G11L. It does not authorize
the new source/test until this decision, a separate independent check, and a
separate decision anchor are all committed.

## Goal, hypothesis, and variable boundary

Goal:

```text
isolate repository/process capability in one narrow owner that cannot choose
paths or objects from caller input, completes every metadata check before
content acquisition, reads exactly two fixed blobs once, and never weakens or
duplicates the frozen AST oracle
```

Hypothesis:

```text
a constant-command Git controller plus an exact later-authorization attestation,
strict metadata-first state machine, exact object sizes, bounded subprocesses,
and one frozen pure-owner delegation can make the fixed read auditable without
granting filesystem or Git capability to the pure extractor
```

Independent variables introduced by this component are limited to:

- exact Git metadata responses;
- exact evaluator/publisher object-read responses;
- exact future execution-owner and preflight identity attestations;
- subprocess timeout/nonzero/malformed/oversize behavior;
- pure-owner delegation return or exception.

No language-mechanics construct, group contract, literal grammar,
classification, schedule, candidate, treatment, gate, threshold, seed,
statistic, artifact schema, selection/final state, or runtime prompt changes.

## Authoritative prior identities

Recovery decision lineage:

```text
G11J decision commit = 0c801dca4740e55fd11579d7e4293d47e7e35ee8
G11J document Git blob = 85bc6ad6eef480e71386120ad7b73e588acd7f49
G11K independent-check commit = 15fb418e23e93651e0b28d2f8264671fec64f6a4
G11K document Git blob = 3dcceb23bbe070492b2ff69b8662746a7e945370
G11L extraction-owner anchor commit = e9b6d174b1c9f9c66132a93dc5c397440f4f8a43
G11L document Git blob = 050f5cd43d4a3584df5199f949e2b17c82cc5106
```

Accepted and frozen pure owner:

```text
G11AI implementation commit = 53c55829fec90f3ab9b0d1c8a33ed292d87a4970
source Git blob = 6c45ecdd4943ba0716407fee638508234e25d2f4
focused-test Git blob = f8558c7872a19ca004991267e3ba82fb0da3ee29
implementation-record Git blob = 44f9bbc70e821ff9a5ef2daa0c8276758f53f9fe
G11AJ independent-check commit = 10c930d70e83b30a041d636a319f49dd92b44b89
G11AJ document Git blob = 77e080c8dcf277593d74c8c251888a21d45ac39e
G11AK implementation-anchor commit = 3dfeb5a73e3204e3ca12f80606416bfb4dc96e20
G11AK document Git blob = 98fd29cb16ac67d6aa68a8818863b4fd20711ce6
G11AL source/test-freeze commit = d241ba6bb6f106dfe8b7e9c0b909c5dc291e35a3
G11AL document Git blob = 74f7fb2292b710b2b09f2ba3238d5b7d07c81834
G11AM freeze-check commit = f23c1ae1aa5f39aa9639edda2ee01e81f835c709
G11AM document Git blob = f426b93df4f5e58bde3a7d4e83f397fe8d21f7b3
```

The pure-owner identity map projected by the execution result is exact:

```text
implementation_commit = 53c55829fec90f3ab9b0d1c8a33ed292d87a4970
source_git_blob = 6c45ecdd4943ba0716407fee638508234e25d2f4
test_git_blob = f8558c7872a19ca004991267e3ba82fb0da3ee29
independent_check_commit = 10c930d70e83b30a041d636a319f49dd92b44b89
implementation_anchor_commit = 3dfeb5a73e3204e3ca12f80606416bfb4dc96e20
source_freeze_commit = d241ba6bb6f106dfe8b7e9c0b909c5dc291e35a3
frozen_source_git_blob = 6c45ecdd4943ba0716407fee638508234e25d2f4
freeze_check_commit = f23c1ae1aa5f39aa9639edda2ee01e81f835c709
```

## Exact eligible objects and historical lineages

Evaluator:

```text
path = tests/test_language_mechanics_v4_study.py
blob = f4b3ac449c9a204544441c1f76004c8d2287bc9c
type = blob
exact size = 43875 bytes
eligible commits =
  56a477eb7e59dc1bf064ac30b6a90b3e76d83d39
  8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd
  5d633736455b7f8703c3e3f0e2b2a8bbedfc6667
  e62cd3821f4c2e279ff2a4d61c45ecfcba3280f9
  e79296a1b9b97ebf7bd8ca831b6971f9fea7aa75
superseded blob = 266bfe45c20665dc245863c73ec644bb5059ac32
```

Publisher:

```text
path = tests/test_language_mechanics_v4_development_publication.py
blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
type = blob
exact size = 38578 bytes
eligible commits =
  c722786a224f6557f52f015e05fc16d43ec6b5e1
  c0b5cb4d1c01b216d237d0ff63d04c65994a1fd4
  0bef976eadf0599dd2c99e56a85255fb53f2a479
  328a29ed55ed53d7f61b8234a4c6955b5a1520f7
  c67e6b16b680c8f1b40fdf1e8445ff8402f9fca4
  0174cf7e3d0b7a94a740155493222ec62c179121
  e79296a1b9b97ebf7bd8ca831b6971f9fea7aa75
superseded blob = 69bd3ed489862751685523592eaeffcfb5c9aa42
```

The exact sizes are metadata, not content. G11AN performed no `git cat-file
blob` request. Size equality is stronger than G11L's positive-size rule and is
now normative; any other size fails before content acquisition.

## Fresh module, focused test, and public API

Only a later anchored implementation may create:

```text
qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_git_owner.py
tests/test_language_mechanics_v4_frozen_test_provenance_git_owner.py
```

The module exports exactly one public symbol:

```python
extract_frozen_test_provenance_from_git(authorization: dict, /) -> dict
```

The one positional-only argument must be an exact built-in `dict`. The public
API accepts no repository path, worktree path, object ID, revision, range,
directory, command, executable, environment, timeout, retry flag, output path,
callback, reader, or pure-owner function.

The repository root is internal and derived from the execution-owner module's
committed location. A private `_repository_root()` seam may be replaced only by
invented tests. The production path is not caller-selectable.

## Exact authorization-attestation schema

Root key order:

```text
schema
schema_version
protocol_identifier
execution_owner_identities
preflight_identities
```

Exact controls:

```text
schema = phase-17g11-v2-git-execution-authorization-v1
schema_version = exact built-in int 1
protocol_identifier = phase-17g11-terminal-artifact-verification-v2
```

`execution_owner_identities` exact key order:

```text
implementation_commit
source_git_blob
test_git_blob
implementation_record_git_blob
independent_check_commit
independent_check_document_git_blob
implementation_anchor_commit
implementation_anchor_document_git_blob
source_freeze_commit
source_freeze_document_git_blob
frozen_source_git_blob
frozen_test_git_blob
freeze_check_commit
freeze_check_document_git_blob
```

`preflight_identities` exact key order:

```text
preflight_commit
preflight_document_git_blob
independent_check_commit
independent_check_document_git_blob
preflight_anchor_commit
preflight_anchor_document_git_blob
```

Every identity value is exact built-in `str`, lowercase full 40-hex. Dict/list/
str/int/bool subclasses, missing/extra/reordered keys, aliases, abbreviated
hashes, uppercase, or symbolic revisions fail at Stage 1 without running Git.
The only permitted equalities are source blob = frozen source blob and focused-
test blob = frozen focused-test blob inside the execution-owner map. Every
other semantic-role duplication, or a value equal to either superseded test
blob, fails before Git.

The later preflight owns the literal values. This input avoids self-reference:
the frozen execution owner cannot contain its future implementation-freeze or
preflight commits, while the caller cannot supply paths or commands. The owner
verifies every supplied identity through fixed path, parent, blob, ancestry,
and HEAD queries before accepting it.

## Frozen future phase paths

The following paths are fixed now and are not caller input:

```text
implementation record = .trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17g11aq-v4-development-frozen-test-provenance-git-execution-owner-implementation.md
independent check = .trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17g11ar-v4-development-frozen-test-provenance-git-execution-owner-independent-check.md
implementation anchor = .trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17g11as-v4-development-frozen-test-provenance-git-execution-owner-implementation-anchor.md
source/test freeze = .trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17g11at-v4-development-frozen-test-provenance-git-execution-owner-source-test-freeze.md
freeze check = .trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17g11au-v4-development-frozen-test-provenance-git-execution-owner-source-test-freeze-independent-check.md
fixed-test preflight = .trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17g11av-v4-development-frozen-test-provenance-fixed-test-extraction-preflight.md
preflight check = .trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17g11aw-v4-development-frozen-test-provenance-fixed-test-extraction-preflight-independent-check.md
preflight anchor = .trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17g11ax-v4-development-frozen-test-provenance-fixed-test-extraction-preflight-anchor.md
```

G11AN, its future independent check G11AO, and decision anchor G11AP are also
fixed single-document phases. No phase may rename a future role after observing
eligible content.

Their exact paths are:

```text
G11AN decision = .trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17g11an-v4-development-frozen-test-provenance-git-execution-owner-decision.md
G11AO decision check = .trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17g11ao-v4-development-frozen-test-provenance-git-execution-owner-decision-independent-check.md
G11AP decision anchor = .trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17g11ap-v4-development-frozen-test-provenance-git-execution-owner-decision-anchor.md
```

## Internal imports and capability allowlist

The execution owner may use only:

```text
pathlib.Path
subprocess
the exact frozen public pure-owner function by one static relative import
```

An implementation may additionally use exact built-in tuple/dict/list/bytes/
str/int operations. No `os.system`, shell, `shlex`, glob, directory walk,
environment discovery, network, dynamic import, `eval`, `exec`, compile,
marshal, pickle, tempfile, file open, direct object-file open, Git library,
model/runtime/QQ package, logging of stdout, or output-file write is allowed.

The static import of the frozen pure owner is the one intended internal owner
dependency. G11L's `source_imports=0` is clarified to mean zero evaluator,
publisher, study, fixture, artifact, historical-reader, or other project-source
imports; it does not prohibit this exact frozen pure-owner import.

The implementation owns private seams only for:

```text
_repository_root()
_run_git(arguments, stdout_limit)
_call_pure_owner(evaluator_bytes, publisher_bytes, metadata_attestation)
```

They are hostile-test seams, not public dependency injection. Any exception
escaping a seam maps to content-free `internal`; normal nonzero/malformed Git
responses use the stage-specific failure below.

## Exact Git executable and command grammar

Executable:

```text
/usr/bin/git
```

Invocation is always a sequence with `shell=False`, stdin disconnected,
stdout/stderr captured, a five-second timeout, locale fixed to `C`, system Git
configuration disabled, and no inherited Git-specific environment variables.
The internal repository root is supplied only as `-C <internal-root>`.

Only these internally generated argument forms are allowed:

```text
rev-parse HEAD
rev-parse <full-commit>^
rev-parse <full-commit>:<fixed-path>
cat-file -t <full-object>
cat-file -s <full-object>
merge-base --is-ancestor <full-commit> <full-commit>
diff-tree --no-commit-id --name-status -r <full-commit>
cat-file blob <authorized-test-blob>
```

There is no generic Git runner reachable from the public API. Metadata stdout
must be at most 4096 bytes and strict ASCII where decoded. Metadata stderr is
never returned and must be at most 4096 bytes. Content stdout must be exactly
43875 or 38578 bytes for its role; content stderr must be empty. Timeout,
signal, missing executable, nonzero return, wrong newline framing, extra token,
wrong case, wrong count, or output over the stage limit is failure.

Only the final two commands are content requests. They occur once each and in
the exact order evaluator then publisher. No `cat-file --batch`, worktree open,
alternate object, retry, fallback, or second Git process is allowed.

## Metadata-first state machine

Stages are exact and monotonic:

```text
0 entry and fresh zero counters
1 authorization schema/type/order/hex/role-distinctness validation
2 internal repository-root and exact HEAD = preflight-anchor verification
3 G11J/G11K/G11L parent, path, blob, one-path and direct-lineage verification
4 frozen pure-owner G11AI/AJ/AK/AL/AM identity, path, blob and ancestry checks
5 evaluator and publisher historical path-to-blob lineage checks
6 authorized object type and exact size checks; superseded objects excluded
7 future execution-owner implementation/check/anchor/freeze/freeze-check checks
8 future preflight/check/anchor parent/path/blob/one-path checks
9 ancestry: both historical freeze checks, G11AM, and G11AU precede G11AX
10 consume authority and request evaluator content exactly once
11 request publisher content exactly once
12 call frozen pure owner exactly once with exact metadata attestation
13 validate the frozen pure-result outer contract and build sanitized wrapper
14 return terminal wrapper and discard byte references
```

All Stage 1-9 checks complete before a content request. A failure at any of
those stages leaves both content-request counts zero. After Stage 10 begins,
authority is consumed permanently even if the command fails or a later stage
fails. Stage 10 failure prevents publisher request. Stage 11 failure prevents
pure-owner delegation. There is no retry/resume API or loop.

The exact pure-owner metadata attestation is constructed internally from the
frozen G11J/G11K/G11L and authorized blob constants. Caller input cannot alter
it.

## Required identity and ownership checks

The metadata stages must verify at minimum:

1. Every named commit/object exists and has the expected full identity.
2. G11J parent and one-path ownership, G11K direct parent/document/one path,
   and G11L direct parent/document/one path are exact.
3. G11AI, G11AJ, G11AK, G11AL, and G11AM form the committed direct freeze
   segment already recorded, with source/test blobs unchanged.
4. Every evaluator/publisher lineage commit resolves its fixed path to the
   exact eligible blob; neither superseded blob is admitted.
5. Both eligible objects are exact `blob` type and exact recorded size.
6. G11AQ changes exactly the new source, new test, and implementation record;
   G11AR/G11AS/G11AT/G11AU each add exactly its one frozen document path.
7. The source/test blobs supplied for G11AQ are unchanged at G11AR through
   G11AU, and the frozen source/test identities equal those accepted blobs.
8. G11AV/G11AW/G11AX are a direct three-document chain; each changes exactly
   its fixed one path and matches its supplied document blob.
9. Current `HEAD` equals G11AX and G11AX descends from G11AM and G11AU.
10. No supplied execution/preflight identity equals a frozen/superseded test
    blob or another semantic role's identity.

No repository-wide discovery, log search, glob, branch name, tag, reflog,
abbreviation, `HEAD~N`, index/worktree comparison, adjacent-path enumeration,
or content-based identification is allowed.

## Pure-owner delegation contract

After both exact byte strings are acquired, call only:

```python
extract_frozen_test_provenance(evaluator_bytes, publisher_bytes, metadata, /)
```

The call count is exactly one. The bytes are never decoded, parsed, printed,
hashed, copied to disk, or inspected by the execution owner. All AST,
classification, projection, sanitation, and privacy semantics remain solely in
the frozen pure owner.

The wrapper validates only the frozen outer contract: exact built-in dict,
exact root key order, exact schema/version/protocol, exact metadata attestation,
exact group order, exact zero/false map keys, and an admitted terminal/status
relationship. It must not reimplement group extraction or accept a private
helper result. A malformed or subclass result maps to `pure_owner_contract`.

## Public execution-result schema

Exact root key order:

```text
schema
schema_version
status
terminal_code
failed_stage
protocol_identifier
pure_owner_identities
execution_owner_identities
preflight_identities
authorized_test_blobs
content_read_counts
pure_result
zero_counts
false_claims
```

Exact controls:

```text
schema = phase-17g11-v2-git-execution-result-v1
schema_version = exact built-in int 1
protocol_identifier = phase-17g11-terminal-artifact-verification-v2
status = extraction_passed | extraction_failed
failed_stage = null | authorization | metadata | evaluator_blob_read |
               publisher_blob_read | pure_owner | internal
```

On a valid pure-owner return, `terminal_code` is exactly the pure owner's
terminal code and `pure_result` is its sanitized returned dict. Wrapper success
requires exact `G11L_EXTRACTION_PASSED`; every admitted pure-owner failure stays
failed and is not relabeled.

Pre-delegation wrapper failures use only:

```text
G11L_EXTRACTION_FAILED:authorization
G11L_EXTRACTION_FAILED:metadata_identity
G11L_EXTRACTION_FAILED:evaluator_blob_read
G11L_EXTRACTION_FAILED:publisher_blob_read
G11L_EXTRACTION_FAILED:pure_owner_contract
G11L_EXTRACTION_FAILED:internal
```

`pure_owner_identities` is the fixed eight-key map above.
`execution_owner_identities` is a validated projection of the authorization
input with exact G11L eight-key order:

```text
implementation_commit
source_git_blob
test_git_blob
independent_check_commit
implementation_anchor_commit
source_freeze_commit
frozen_source_git_blob
freeze_check_commit
```

`preflight_identities` is a validated three-key projection:

```text
preflight_commit
independent_check_commit
preflight_anchor_commit
```

`authorized_test_blobs` key order is evaluator, publisher. `content_read_counts`
key order is:

```text
evaluator_test_blob
publisher_test_blob
worktree_test
source_blob
artifact
fixed_input
```

The first two count content requests, including a failed/short request, because
authority is consumed at request time. The remaining four are always exact
built-in int zero.

`pure_result` is exact `None` before a valid delegation result. Wrapper
`zero_counts` exact keys are:

```text
worktree_test_reads
source_reads
source_imports_other_than_frozen_pure_owner
compile_calls
execute_calls
pytest_calls
artifact_reads
fixed_input_reads
selection_final_operations
network_calls
model_calls
runtime_calls
```

All values are exact zero. Wrapper `false_claims` exact keys are:

```text
source_provenance_extracted
artifact_provenance_extracted
runtime_provenance_extracted
old_g11_success
g12_authorized
```

All values are exact built-in `False`.

No raw stdout/stderr, repository root, command, path beyond the two public
authorized paths, source/test bytes, AST dump, exception text, environment,
private identifier, prompt, URL, secret, search evidence, or model output may
appear in the result.

## Failure precedence and exception boundary

Precedence follows stage order. The first failed stage is terminal. Expected
shape/nonzero/malformed/timeout conditions are converted inside their exact
seam to the stage-specific code. Any exception escaping `_repository_root`,
`_run_git`, `_call_pure_owner`, wrapper construction, or public sanitation is
`internal`, regardless of exception class.

The implementation must not use stage-sensitive handling of a private
exception outside its seam. Normal expected rejections use explicit sentinel
return values, preserving the corrected pure-owner exception rule.

On every failure, returned metadata contains only already validated identities
and counts. Unvalidated caller values are not echoed. Content bytes and Git
stderr are never returned.

## Invented-only focused test matrix

The focused tests import only the new execution owner and allowed standard
library/pytest support. They must not import evaluator, publisher, study,
fixture, artifact, historical reader, or frozen real test modules.

An invented transcript/object-store seam supplies deterministic Git responses.
It may use the real constant query arguments but returns invented content; no
real `cat-file blob` process is allowed. Invented Python bytes are padded with
comments to the exact 43875/38578 lengths.

Required positive tests:

- complete metadata transcript, evaluator read then publisher read, exact
  counts, one pure-owner call, exact wrapper projection;
- at least one end-to-end delegation through the real frozen public pure-owner
  function using locally authored invented bytes;
- accepted pure-owner semantic failure is preserved without retry;
- metadata command transcript contains only the fixed allowlist.

Required hostile families:

1. every authorization root/nested missing, extra, reordered, subclass,
   uppercase, short, duplicate-role, superseded-blob, and wrong-control case;
2. HEAD, parent, one-path diff, document blob, direct ancestry, path-to-blob,
   source/test continuity, or preflight-chain mismatch at every role;
3. object missing/wrong type/zero/wrong exact size and superseded/adjacent blob;
4. runner timeout, missing executable, signal/nonzero, malformed ASCII,
   wrong newline/token count, stdout/stderr overflow, and escaped exception;
5. evaluator short/long/error read prevents publisher; publisher short/long/
   error read prevents delegation; duplicate/reversed content request rejected;
6. pure-owner call zero/two/reversed, exception, subclass/malformed root,
   metadata mismatch, illegal terminal/status, and raw-byte leak attempt;
7. attempted caller path/revision/blob/command/runner/callback/environment/
   output target is rejected by the one-argument API;
8. prohibited subprocess form, shell use, worktree/file open, dynamic import,
   compile/eval/exec/network/model/runtime/QQ/output-write capability absent by
   static AST/import/call inspection;
9. every wrapper success/failure replay-validates exact key order, types,
   counts, zero/false maps, privacy bounds, and no raw sentinel leakage.

Exact boundaries require tests at metadata stdout/stderr 4096/4097 bytes,
timeout at accepted completion versus timeout failure, and content sizes exact
minus one/exact/plus one.

The only later focused command is frozen as:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_frozen_test_provenance_git_owner.py
```

No other project test, broad pytest, real authorized object read, coverage,
publisher/evaluator command, or fixed process may run in implementation/check.

## Non-collapsible next topology

```text
G11AN decision
-> G11AO independent decision check
-> G11AP decision anchor
-> G11AQ fresh execution-owner implementation + invented focused test
-> G11AR independent implementation check
-> G11AS implementation anchor
-> G11AT source/test freeze record
-> G11AU independent freeze check
-> G11AV metadata-only fixed-test preflight
-> G11AW independent preflight check
-> G11AX preflight anchor
-> one fixed extraction process
-> one sanitized G11AY supplement or failure record
```

Every arrow crosses a separate document and commit where named. No fixed-test
content metadata query beyond already recorded object type/size, and no content
read, is authorized by G11AN/AO/AP/AQ/AR/AS/AT/AU alone.

## Privacy, observability, and access accounting

G11AN used committed research documents, one bounded read of the frozen pure-
owner public schema, and exact Git metadata only. It did not request either
eligible object's content. Because an interrupted delegated draft also
performed metadata preparation, this record makes no false session-global
exact count claim for metadata-only queries; only the main-thread queries used
as decision evidence are counted below.

```text
main-thread evaluator/publisher blob type queries = 1 / 1
main-thread evaluator/publisher blob size queries = 1 / 1
delegated metadata-only query count = not used as decision evidence
eligible evaluator/publisher blob content reads = 0 / 0
frozen pure-owner source public-schema reads = 1
worktree frozen-test reads = 0
other existing source/test reads = 0 / 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
manifest/development operations = 0 / 0
selection/final operations = 0 / 0
publisher/evaluator execution = 0 / 0
pytest/compile/coverage = 0 / 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test changes = 0 / 0
```

The document contains only paths, hashes, sizes, schemas, abstract commands,
and invented-test requirements. It contains no frozen content, source snippet,
artifact value, runtime/chat/private identifier, prompt, URL, secret, search
evidence, or model output.

## Rollback, limitations, and stopping rules

Before commit, rollback is deletion of G11AN only. The exact reliable boundary
remains committed G11AM:

```text
f23c1ae1aa5f39aa9639edda2ee01e81f835c709
```

Any independent-check ambiguity or contradiction requires a standalone
correction; it cannot be guessed during implementation. Any implementation or
focused-test failure receives its own research record before correction. The
pure owner cannot be edited to accommodate execution-owner difficulty.

This decision does not prove that the eligible test contents satisfy the five
groups. It does not authorize a fixed extraction, supplement, protocol
redraft, artifact access, selection/final work, old G11 success, or G12.

## Activation and next gate

```text
G11AN draft authority = documentation and Git metadata only
after G11AN commit = independent decision check only
after passing G11AO commit = standalone G11AP decision anchor only
execution-owner source/test implementation = unauthorized until G11AP commits
fixed test content authority = false
Git execution process authority = false
```

G11AN does not prewrite its own future commit or document blob. G11AO must bind
the actual committed G11AN identities, challenge every ambiguity-to-decision
mapping, and fail closed before any implementation anchor is eligible.
