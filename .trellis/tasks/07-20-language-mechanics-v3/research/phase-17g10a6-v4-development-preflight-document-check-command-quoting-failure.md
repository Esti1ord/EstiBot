# Phase-17G10A6 V4 development preflight document-check command quoting failure

## Event and conclusion

After the corrected Phase-17G10 draft was written, a doc-only final check was submitted through the orchestration
JavaScript wrapper. The wrapper used a JavaScript template literal for a shell command whose embedded Python program
contained a literal Markdown fence string. The backticks terminated the outer JavaScript source unexpectedly and the
wrapper failed with:

```text
SyntaxError: Unexpected identifier 'text'
```

The orchestration source failed before evaluation reached any nested tool call. Therefore no shell command, Git
command, document read, source/path check, fixed metadata/content check or publisher action from that wrapper executed.

This is a document-check command quoting/orchestration failure. It is not a G10 preflight protocol, implementation,
path-scope, fixed-input, Git-index, output-absence or publisher finding.

## Exact failed operation scope

The intended nested checks were:

```text
G10 tracked/untracked whitespace diagnostics
G10 Markdown fence count
doc-only extraction of the SOURCE_PROTOCOL_PATHS block
SOURCE_PROTOCOL_PATHS count/sort/no-fixed-input assertions
implement/check context no-drift assertion
workspace status inspection
```

Observed execution:

```text
outer JavaScript parse = failed
nested exec_command calls created = 0
nested shell commands executed = 0
Git commands executed by failed wrapper = 0
G10 document checks executed by failed wrapper = 0
source/fixed/spent/output paths accessed by failed wrapper = 0
publisher imports/calls = 0 / 0
```

No result from the failed wrapper is admitted as passing evidence.

## Root cause

The wrapper used a JavaScript template literal delimited by backticks. The intended Python script compared a document
line with a literal triple-backtick Markdown fence. Even though the fence belonged logically to the nested shell/Python
program, it was parsed first as part of outer JavaScript source and ended the template literal.

```text
outer language = JavaScript template literal
nested languages = shell heredoc + Python
conflicting token = backtick
failure stage = outer parse before tool orchestration
```

This failure says nothing about the G10 document content because the checker never reached it.

## Corrected command design

The corrected wrapper removed literal backticks from the outer template source. The Python check constructed the fence
token as `chr(96) * 3`, and the command string used quoting that did not conflict with JavaScript delimiters.

The equivalent doc-only checks then completed:

```text
G10 whitespace diagnostics = empty, pass
G10 Markdown fence parity = 72 fences, even, pass
SOURCE_PROTOCOL_PATHS = 24 / 24, sorted, pass
fixed input paths inside SOURCE_PROTOCOL_PATHS = 0, pass
future G10 and G10B paths present = 2 / 2, pass
implement/check context modifications = 0 / 0
status inspection = pass
```

These were document/context/status checks only. They did not rerun Git lineage, raw-index, fixed object metadata,
safe-parent/output absence or publisher commands. Those pre-draft results remain separately recorded in G10 and are not
manufactured by this correction.

## Evidence and claim boundary

```text
implementation finding = false
preflight protocol finding = false
fixed-input observability finding = false
document content finding = false
checker quoting correction required = true
corrected equivalent document check = pass
```

G10 must retain this standalone checker failure in its related source/protocol scope and must not report that every
draft-phase checker succeeded on its first invocation.

## Privacy, safety and authorization

```text
fixed manifest/development accesses in G10A6 phase = 0 / 0
spent publisher/historical reader accesses = 0 / 0
publisher imports/calls = 0 / 0
receipt/result/failure writes = 0 / 0 / 0
source/test/context/spec changes caused by failure = 0 / 0 / 0 / 0
selection/final operations = 0 / 0
```

This failure does not authorize G10 context additions, publisher invocation, fixed input worktree access or any role
advancement.

## Next gate

Retain this document alongside the corrected G10 draft. G10B must verify the corrected document checks and preserve the
distinction between an orchestration failure with zero nested execution and the substantive preflight checks.

```text
G10 draft remains eligible for independent review = true
G10A6 context additions in this phase = 0
publisher invocation = unauthorized
fixed development execution = unauthorized
```

## Named documentation checks

This A6 record permits only its own whitespace/fence check and status inspection. Do not add context, run publisher,
touch fixed/spent paths or modify source/test/spec.

```text
initial corrected equivalent G10 check = 24 / 24 paths before A6 existed, pass
final G10 check after adding A6 to related scope = 25 / 25 paths, sorted, pass
G10 whitespace diagnostics = empty, pass
G10 Markdown fence parity = 72 fences, even, pass
A6 whitespace diagnostics = empty, pass
A6 Markdown fence parity = 18 fences, even, pass
implement/check context modifications = 0 / 0
status = G10 + A6 untracked, plus three pre-existing unrelated dirty paths
fixed/spent/source/import/pytest/publisher operations in record check = 0
```
