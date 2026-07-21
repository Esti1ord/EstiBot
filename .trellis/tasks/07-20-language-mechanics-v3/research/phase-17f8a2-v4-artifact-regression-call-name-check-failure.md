# Phase-17F8A2 V4 artifact regression call-name check failure

## Failure decision

The second exact artifact-regression run produced:

```text
passed = 7
failed = 1
fixed evidence disagreement = false
publisher import/call = 0
```

The remaining failure was another static-test false positive. The pure owner calls a compiled regular expression's
`.search()` method for local validation. A context-free call-name set classified that method as an external search
capability even though the parsed import set is exactly standard-library dataclass/hash/regex plus the pinned canonical
owner.

## Scope and correction

No fixed file, owner, publisher or runtime source changed. The correction removes only the ambiguous bare method name
`search` from the forbidden call-target set. External search remains covered by:

- the exact owner import allowlist;
- absence of publisher/runtime/search/network client imports;
- dynamic guarded replay that fails on any search, publisher, runtime, OneBot/QQ, socket, subprocess or HTTP import;
- byte-identical pure-owner replay and zero-count claims.

The fixed runner, fixed publication functions and CLI `main` retain both exact static call-name exclusion and dynamic
module-import exclusion.

## Privacy, rollback and next gate

No fixture literal, chat, QQ identifier, prompt, URL, secret, private path or exception payload was emitted. The fixed
publisher stayed unimported and uncalled. Continue with the exact same single-file pytest target; any evidence mismatch
must be retained rather than weakening a literal identity, chain, signature, schema or schedule expectation.

```text
artifact regression = correction pending
fixed artifacts = unchanged
publisher = permanently spent
development evaluator = unauthorized
```
