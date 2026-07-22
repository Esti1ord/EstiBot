# Phase-17G11AA V4 development frozen-test provenance import-binding-header independent check

## Independent-check decision

Committed Phase-17G11Z fails this documentation-only independent check. It
closes G11Y's import alias, order, branch, star, and three-call-site ambiguity,
but its full-scope competition scan conflicts with its retained lexical-scope
model for lambda, comprehension, and generator bindings.

```text
G11Z independent-check decision = fail closed
G11Y import-binding-header finding fully closed = false
G11Z modification in this phase = forbidden and not performed
pure owner implementation = unauthorized
invented focused tests = unauthorized
fixed test content authority = false
```

The remaining choice is observable. Treating a comprehension target or lambda
parameter as an enclosing function/module/class competitor can incorrectly
cancel an otherwise exact import for unrelated assertions. Isolating it in its
Python expression scope instead requires a scope identity and shadow rule that
G11Z explicitly does not define.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11Z gives every Import/ImportFrom
header and every Name call site one total, exclusive, scope-correct three-state
result using only Stage-5A facts
```

Hypothesis:

```text
G11Z is sufficient only if its full-scope competition table distinguishes
bindings owned by retained evidence scopes from lambda/comprehension/generator
expression scopes without globally leaking one into the other
```

Scope was limited to committed G11X, G11Y, and G11Z research documents,
retained G11N/G11P/G11R/G11U clauses incorporated by them, and exact Git
commit, parent, changed-path, document-blob, and ancestry metadata. No source,
test, frozen blob, artifact, fixed input, Trellis context, code import, compile,
execution, or pytest access occurred.

## Committed identity and ownership evidence

```text
G11X nested-Name correction commit = 52c96e31e1eba955558e125b8871e2498883185b
G11X document Git blob = 09f6fb0d74664315e37acf6a45f20a8a8afe9505

G11Y failed check commit = 021e65d772ddc7eb94f4f8ee838c89340ddc26a7
G11Y document Git blob = 75b1711231d2ec71958dda7bc4fa3a60ca09026d

G11Z import-header correction commit = f6984f721f0a1b313635d349ea7b7cbc26654275
G11Z parent = 021e65d772ddc7eb94f4f8ee838c89340ddc26a7
G11Z document Git blob = 73c93683d7912f52cfc01f3cb2d79ac73c3001cc
G11Z changed paths = exactly one added import-binding-header correction document

G11X -> G11Y -> G11Z direct lineage = pass
```

G11Z is correctly isolated after G11Y and modifies no earlier record. G11AA
does not prewrite its own future commit or document blob.

## Areas that pass

### Per-alias import projection

G11Z freezes one header per alias and deterministic statement/alias order.

```text
Import with asname -> asname
unaliased Import -> first dotted component
ImportFrom non-star with asname -> asname
ImportFrom non-star without asname -> alias.name
ImportFrom star -> one star-ambiguity header and no exact identifier
```

Multi-alias and duplicate projected identifiers remain distinct competing
headers. Relative level and `ImportFrom.module`, including `None`, do not alter
the projected identifier. No module or value is imported.

### Exact record, direct-body eligibility, and branch lists

The private record contains only binding kind, projected identifier when
present, scope identity, statement order, alias index, direct-body, and branch
facts. Direct eligible imports must be earlier elements of the same retained
module/function/async-function/class body.

The branch-local list covers every supported Python statement-owned nested body
relevant to the contract: `If`, sync/async `For`, `While`, `Try`, `TryStar`,
handlers, `With`, async `With`, and `Match` cases. Nested branch bodies remain
branch-local. Decorators, defaults, annotations, class bases, and class
keywords do not project body import headers.

Retained AST body/field traversal supplies deterministic occurrence order for
branch-local facts; line and column positions are not used. `TryStar`
availability is part of the parsed interpreter's AST surface and does not
change the closed branch rule.

### Star behavior and three-state totality

An earlier direct or branch-local same-scope star is a universal runtime veto;
a later star or star in another scope has no effect. A star never guesses an
identifier. Earlier star plus exact import remains ambiguous runtime.

The private function's states are total and exclusive for its stated header
table:

```text
exact_import_source
import_ambiguous_runtime
no_import_fact
```

Later unrelated headers do not prevent `no_import_fact`; a later matching
exact header produces ambiguous runtime. A direct exact import plus later star
may remain source, while a later exact assignment/import competitor invalidates
it under the retained any-reassignment rule.

### Call-site mapping and no-value boundary

Whole-side Name, terminal binding-RHS Name, and direct-expression nested Name
invoke the same import function. `no_import_fact` alone continues to the
whole-side one-hop assignment classifier; at terminal sites it maps to runtime.
No import header produces a value, binding-RHS traversal, second hop,
hash/equality fact, or provenance category.

The two owner imports, ten stages, positional-only API, metadata/result schemas,
sanitation order, projection/privacy contracts, and check-before-anchor gate
remain unchanged.

## Material finding: lambda/comprehension/generator bindings have no consistent scope owner

G11Z says the lexical scopes remain exactly:

```text
module body
function body
async-function body
class body
```

Its full-scope competition scan nevertheless includes:

```text
parameter of the current function/lambda scope
comprehension/generator target in the applicable retained scope
exact import plus lambda, comprehension/generator binding in the same scope
```

This permits two incompatible implementations.

### Interpretation A: expression bindings compete in the enclosing retained scope

An implementation can record every lambda parameter and comprehension/
generator target against the enclosing module/function/class scope identity.
Then this abstract unrelated shape invalidates the import:

```text
import N
an unrelated comprehension elsewhere uses target N
assert bound_root[canonical_locator] == [N]
```

The exact earlier import and comprehension target appear as competing headers,
so the nested Name becomes runtime-dependent. Under Python's scope behavior,
the comprehension target does not rebind the enclosing `N`; a lambda parameter
likewise does not compete outside its lambda.

### Interpretation B: expression bindings own hidden expression scopes

An implementation can instead isolate lambda parameters and comprehension/
generator targets. That preserves the outer import, but G11Z provides no such
scope identity: the exact header function accepts only the retained lexical
scope identity, and the retained list explicitly excludes lambda and
comprehension scopes.

Without an expression-local shadow environment, this direct candidate is also
ambiguous:

```text
import N
assert bound_root[canonical_locator] == [N for N in values]
```

The Name in the comprehension body can use the outer exact import and become
source-referenced, or it can be shadowed by the comprehension target and become
runtime-dependent. The outer comprehension node is already runtime-dependent,
but the private three-call-site/header-state oracle and nested test matrix still
claim one exact leaf result. More importantly, globally recording the target to
fix this local case corrupts unrelated assertions as shown above.

Lambda defaults versus lambda body parameters and the outermost iterable of a
comprehension have different Python evaluation environments. G11Z does not
select Python-precise semantics or a conservative expression-wide runtime
rule, so an implementation cannot derive one unique header table from Stage 5A.

This is material because full-scope competition is used at all three Name call
sites. It can change `exact_import_source` to `import_ambiguous_runtime`, which
changes source/runtime group classification and the first root terminal.

## Required correction

A new standalone correction must preserve G11Z's import projection and choose
one bounded expression-scope model. A mechanically narrow model is:

1. lambda parameters and comprehension/generator targets never enter the
   enclosing retained scope's competition table;
2. function/async-function parameters enter only that function's retained
   body scope; class/function definition names still bind only their containing
   retained scope;
3. every Name recursively located anywhere inside a `Lambda`, `ListComp`,
   `SetComp`, `DictComp`, or `GeneratorExp` expected subtree is terminal
   `runtime_dependent` without calling the import-header function;
4. no lambda/comprehension/generator-local binding can invalidate an import for
   an assertion outside that expression subtree;
5. the outer runtime expression state remains unchanged, and conflicting
   literal descendants may still outrank it under the retained recursive rule
   if the protocol continues to inspect them.

This conservative rule avoids reproducing Python's differing lambda-default,
comprehension-iterable, target, guard, and body environments while remaining
header-only. If Python-precise shadowing is chosen instead, the correction must
freeze separate expression-scope identities and exact field-position routing
for every Name; it cannot be inferred from `applicable retained scope`.

The invented oracle must distinguish:

- outer import plus unrelated lambda parameter of the same spelling;
- outer import plus unrelated comprehension/generator target;
- Names in lambda defaults and bodies;
- Names in every comprehension iterable, target-dependent body, guard, key,
  and value position;
- nested comprehensions with repeated targets;
- assertions before and after unrelated expression-local bindings;
- whole-side assignment RHS and direct-expression nesting cases.

## Other targeted checks

The following did not produce separate findings:

- branch-local occurrence order derives from retained AST body/field order;
- earlier/later/branch/cross-scope star interactions are explicit;
- duplicate projected identifiers in one multi-alias statement remain separate;
- `ImportFrom.module is None`, relative level, and source spelling do not alter
  alias projection;
- `Match` case bodies are branch-local in the retained enclosing scope and do
  not create separate match-case scopes;
- function and class bodies retain independent exact scope identities;
- a direct import plus later matching assignment/import is ambiguous runtime,
  while later unrelated headers do not compete;
- `no_import_fact` is exact when only later stars or unrelated identifiers
  exist;
- whole-side continuation versus terminal-site mapping is explicit;
- metadata, privacy, projection, sanitation, and implementation gates remain
  intact.

## Privacy, observability, and rollback

This record contains only committed research identities, abstract import and
scope shapes, fixed classifications, and zero-access claims. It contains no
source/test content, frozen bytes, artifact/fixed-input value, runtime literal,
metric/sample row, chat/private identifier, prompt, URL, secret, search
evidence, or model output.

Observed G11AA operations:

```text
committed G11X/G11Y/G11Z and retained document reads = documentation only
exact Git commit/parent/path/blob/ancestry metadata checks = performed
existing source/test/frozen-blob reads = 0 / 0 / 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
manifest/development/selection/final operations = 0 / 0 / 0 / 0
Trellis context/spec reads or changes = 0 / 0
imports/compile/execute/pytest = 0 / 0 / 0 / 0
source/test/data changes = 0 / 0 / 0
G11Z changes = 0
staging/commit = 0 / 0
```

While uncommitted, rollback is deletion of G11AA only. The authoritative
boundary remains committed G11Z with implementation authority false.

## Checks, decision, and next gate

```text
G11X/G11Y/G11Z commit/parent/blob/one-path ownership = pass
G11X -> G11Y -> G11Z direct ancestry = pass
Import dotted/as/multi per-alias projection = pass
ImportFrom alias/relative/star/module-None projection = pass
exact record and direct-body earlier eligibility = pass
supported control-flow branch-local list and occurrence order = pass
full-scope earlier/later exact competition = pass outside expression scopes
star earlier/later/branch/cross-scope behavior = pass
three-state function totality and call-site mapping = pass
lambda/comprehension/generator competition ownership = fail, contradictory
whole-side/RHS/direct nested no-value behavior = pass
two imports/ten stages/API/metadata/privacy/projection retention = pass
G11Z independent-check decision = fail closed
```

Next gate:

```text
authorized = new standalone pre-access expression-scope correction
required afterward = independent check and separate correction anchor
not authorized = pure-owner source/test implementation, focused pytest, Git execution owner
forbidden = existing/frozen test reads, source, artifacts, fixed inputs,
            Trellis context, protocol implementation, and G12
```
