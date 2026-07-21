# Phase-17F8B2 V4 artifact-regression source-mode check failure

## Failure decision

The first exact run after adding direct frozen-source blob binding produced:

```text
passed = 8
failed = 1
owner/canonical blob mismatch = false
fixed evidence disagreement = false
publisher path/import/call = 0/0/0
```

The failure was an over-strict local filesystem-mode expectation for an allowed historical source dependency. The
canonical decoder is a regular, single-link, non-executable file with the exact committed Git blob, but this checkout's
permission bits are `0664` rather than `0644`. Git records both as non-executable mode `100644`.

## Goal, hypothesis and scope

The added check correctly aims to prevent mutable current owner or canonical code from becoming a trusted oracle for
fixed identities and deep validation. Exact Git blob identity proves the relevant source bytes; regular, non-symlink,
single-link and non-executable checks bound the local file shape.

Requiring local group-write policy to equal the artifact publication mode does not strengthen source-byte provenance
and is not part of the frozen-source contract. The six published evidence files continue to require exact local mode
`0644` because that mode is explicitly part of their publication identity.

Only the uncommitted historical regression and this failure record are in scope. No fixed evidence, owner, canonical
decoder, publisher, runtime or production source changed.

## Correction rule

For the two allowed historical source dependencies, require:

```text
regular = true
symlink = false
link count = 1
executable bits = 0
Git blob = exact literal committed identity
```

Keep exact mode `0644` for the six fixed publication artifacts. This separates repository source-mode semantics from
the stricter durable-artifact mode contract without weakening byte identity.

## Privacy, safety, observability and rollback

The failure output disclosed only generic source metadata and assertion integers. It contained no fixture case,
candidate, context, style, speaker, prompt, URL, secret, private path, real chat or QQ identifier. The publisher was not
resolved, opened, imported or called, and no runtime, process or network capability ran.

The fixed publisher remains spent. Rollback removes only this uncommitted checker refinement and record; it never
changes or republishes fixed evidence.

## Next gate

Apply the source-specific non-executable plus exact-blob rule and rerun only the artifact regression's exact file target.
Any further material failure must be retained separately. Fixture lifecycle and development evaluator work remain
unauthorized until the corrected regression, validation, commit and later lifecycle audit complete.
