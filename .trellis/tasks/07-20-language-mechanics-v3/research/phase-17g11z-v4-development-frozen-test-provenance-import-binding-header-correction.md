# Phase-17G11Z V4 development frozen-test provenance import-binding-header correction

## Candidate status and correction boundary

This standalone pre-access correction closes only the import-binding-header
finding in committed Phase-17G11Y. It retains G11X's root-only Name dispatch,
terminal nested-Name no-substitution rule, recursive precedence, provenance,
coverage, and every other clause that G11Y passed.

```text
G11X nested-Name correction = retained as committed evidence
G11Y independent-check failure = retained
G11Z state = draft, uncommitted, non-authoritative
pure owner implementation authority = false
invented focused test authority = false
fixed test content authority = false
```

G11Z changes research documentation only. It does not read or modify source,
tests, frozen blobs, artifacts, fixed inputs, Trellis context, runtime data, or
an earlier research record. It performs no code import, compile, execution,
pytest, staging, or commit operation.

## Goal, hypothesis, and scope

Goal:

```text
freeze one exact header-only projection and uniqueness oracle for every static
Import and ImportFrom form used by whole-side, binding-RHS, and nested Name
classification
```

Hypothesis:

```text
per-alias identifier projection plus earlier direct-body eligibility, full-scope
competition, and explicit star ambiguity yields one source-versus-runtime state
without importing a module or observing a value
```

Scope is limited to committed G11X/G11Y research documents and exact Git
commit, parent, changed-path, and document-blob metadata. No implementation or
fixed content is consulted.

## Exact committed inputs and lineage

```text
G11X nested-Name correction commit = 52c96e31e1eba955558e125b8871e2498883185b
G11X document Git blob = 09f6fb0d74664315e37acf6a45f20a8a8afe9505

G11Y failed independent-check commit = 021e65d772ddc7eb94f4f8ee838c89340ddc26a7
G11Y document Git blob = 75b1711231d2ec71958dda7bc4fa3a60ca09026d

G11Y direct parent = 52c96e31e1eba955558e125b8871e2498883185b
G11X -> G11Y direct lineage = pass
```

Each input commit adds exactly its own standalone research document. G11Z does
not prewrite its future commit or document blob.

## Exact supersession and retention

G11Z supersedes only G11X's unresolved import-header identity test with the
mechanical projection, eligibility, competition, and star rules below.

G11X's no-substitution boundary remains exact:

- only a whole expected-side `ast.Name` may use the retained one-hop assignment
  RHS classifier;
- every Name inside that RHS and every Name below a direct non-Name root is a
  terminal header-only leaf;
- no terminal Name traverses or substitutes assignment RHS, returns a
  normalized value, participates in hash/equality, or adds the name provenance
  category.

No literal grammar, expression classifier, recursive precedence, public schema,
or Stage-5 candidate admission rule is changed.

## Stage-5A import-header projection

Stage 5A projects import headers from parsed AST structure only. It never
imports, loads, resolves, or inspects the referenced module or imported value.

### `ast.Import` aliases

For each `ast.alias` in one `ast.Import.names` list, project exactly one binding
header in list order.

```text
if alias.asname is not None:
    bound_identifier = alias.asname
else:
    bound_identifier = first component of alias.name split at the first "."
```

Examples of the frozen projection are:

```text
import package.child          -> package
import package.child as pc    -> pc
import alpha, beta.gamma      -> alpha, beta
import alpha as a, beta as b  -> a, b
```

Each alias is a separate header even when aliases share one statement. Header
order is statement occurrence first, then alias list index. Two aliases that
project the same identifier are two competing headers, not one collapsed
header.

### `ast.ImportFrom` aliases

For each `ast.alias` in one `ast.ImportFrom.names` list, process it in list
order:

```text
if alias.name == "*":
    project one star-ambiguity header and no exact identifier header
else if alias.asname is not None:
    bound_identifier = alias.asname
else:
    bound_identifier = alias.name
```

`ImportFrom.level`, `ImportFrom.module`, relative-dot count, and source module
spelling do not change the projected identifier. Therefore:

```text
from package import item       -> item
from package import item as i  -> i
from . import item             -> item
from ..package import item     -> item
from package import *          -> star ambiguity only
```

A star alias never creates a guessed exact identifier. No runtime module export
set, `__all__`, attribute, or filesystem value may be consulted.

## Exact header record

Each exact import header is a private record with only:

```text
binding_kind = import_exact
bound_identifier
lexical_scope_identity
statement_occurrence_order
alias_index
direct_scope_body = true | false
branch_local = true | false
```

Each star header is the same record shape without `bound_identifier` and with:

```text
binding_kind = import_star_ambiguity
```

The record contains no module value, source text, path, URL, line/column number,
AST dump, imported object, or execution result. Scope/order identities remain
private and are never emitted.

## Lexical eligibility of exact import headers

An exact import header is eligible for `source_referenced` only when its import
statement is a direct element of the current lexical scope's top-level body
sequence and its retained lexical occurrence order is earlier than the
consuming assertion.

The lexical scopes remain exactly:

```text
module body
function body
async-function body
class body
```

An import directly in one such body's statement list may be eligible for an
assertion in that same scope. A nested function or class owns a separate scope;
its imports do not bind an enclosing or sibling scope, and outer imports do not
become same-scope headers inside it.

Decorators, function defaults, keyword defaults, annotations, class bases, and
class keywords are not body statements and never project body binding headers.

### Branch-local and control-flow imports

An import is branch-local and ineligible as an exact source header when it is
inside any nested statement list owned by:

```text
If body or orelse
For or AsyncFor body or orelse
While body or orelse
Try or TryStar body, handler body, orelse, or finalbody
ExceptHandler body
With or AsyncWith body
Match case body
```

This includes imports beneath further nested control-flow statements. A
branch-local exact import does not become eligible merely because its textual
occurrence precedes the assertion. It remains a competing/ambiguous local
binding fact and therefore yields runtime behavior under the uniqueness rule.

The consuming assertion uses its retained lexical occurrence order. A direct
scope-body import must precede that assertion; an import appearing only later
is not an earlier eligible header. No later statement acts retroactively.

## Full-scope binding competition scan

Before classifying any Name, Stage 5A completes a header-only scan of the entire
same lexical scope. The scan records every retained binding kind without
traversing an assignment RHS or executing a value.

For identifier `N`, a competing binding header includes any same-scope header
for `N` from the retained model, including:

```text
another exact Import or ImportFrom alias
Assign, AnnAssign, AugAssign, or NamedExpr target
tuple/list/starred unpack target
parameter of the current function/lambda scope
function, async-function, or class definition binding
comprehension/generator target in the applicable retained scope
any other retained local binding or reassignment header
```

The exact import header itself is excluded from its own competition count.
Every other same-identifier header competes whether it occurs earlier or later
than the consuming assertion, matching the retained any-reassignment rule.

Consequently, all of these are runtime-dependent rather than source-referenced:

- duplicate imports of the same projected identifier;
- duplicate projected identifiers inside one multi-alias statement;
- import plus assignment/annotation/augmentation/unpacking/NamedExpr;
- import plus parameter, function, async-function, class, lambda, or retained
  comprehension binding in the same scope;
- one earlier exact import followed by a later competing non-import binding;
- one earlier exact import followed by a later exact duplicate import;
- a branch-local exact import, alone or alongside a direct exact import;
- an import that exists only after the assertion;
- an import only in an enclosing, nested, sibling, or cross scope.

A later unrelated binding for a different identifier does not compete.

## Star-import ambiguity

An `ImportFrom` star creates no exact identifier. It affects header-only
classification through this fixed mechanical rule:

```text
earlier direct same-scope star header
  -> runtime_dependent for every expected Name in that scope

earlier branch-local same-scope star header
  -> runtime_dependent for every expected Name in that scope

star header whose lexical occurrence is later than the consuming assertion
  -> no effect on that assertion

star header in another lexical scope
  -> no effect
```

The branch-local rule is deliberately conservative: any branch-local star whose
retained lexical occurrence precedes the consuming assertion is treated as a
possible earlier-path import for every identifier, without path analysis.
Mutually exclusive branches, guards, exception paths, and loop execution are
not evaluated.

An earlier star plus one otherwise unique earlier eligible exact import still
returns runtime-dependent because import provenance is not exact. A star-only
case never becomes source-referenced. A later star does not invalidate an
already eligible earlier exact import for an earlier assertion.

## Exact shared Name-header decision function

Whole-side Name classification, terminal Names inside the one-hop
`binding_rhs_classifier`, and nested Names inside direct expressions all invoke
one exact private header function with:

```text
identifier
lexical scope identity
consuming assertion occurrence order
complete same-scope binding-header table
```

The private function returns exactly one header state:

```text
exact_import_source
import_ambiguous_runtime
no_import_fact
```

It returns `exact_import_source` if and only if all conditions hold:

1. exactly one exact import header projects the identifier in the same scope;
2. that header is direct-body, non-branch-local, and earlier than the consuming
   assertion;
3. no other same-identifier binding header exists anywhere in the same scope;
4. no direct or branch-local star-ambiguity header precedes the assertion in
   that scope.

It returns `import_ambiguous_runtime` when an identifier-matching exact import
header exists but any uniqueness/order/direct-body condition fails, or when an
earlier direct/branch-local star ambiguity exists for the scope. It returns
`no_import_fact` only when no same-scope exact import header projects the
identifier and no earlier applicable star ambiguity exists. A later star and
imports of unrelated identifiers do not prevent `no_import_fact`.

The function returns no normalized value and never imports or examines a
module. Its public mapping depends only on the retained Name call site below.

### Interaction with whole-side assignment classification

For a whole expected-side Name, retain G11X/G11U dispatch:

- `exact_import_source` returns `source_referenced`;
- `import_ambiguous_runtime` returns `runtime_dependent` and prevents any
  assignment-derived complete/result state;
- only `no_import_fact` permits the retained one-hop assignment classifier to
  produce complete, conflicting, runtime-dependent, source-referenced, or
  derived;
- competition found by the full-scope scan makes both import and assignment
  uniqueness fail under retained rules;
- invalid whole-side Names add no provenance category.

The shared import function does not replace or traverse the one-hop assignment
RHS classifier. An earlier direct or branch-local star is therefore a universal
runtime veto for a whole-side Name at that assertion, including a Name that
would otherwise have an eligible literal assignment. A later star is not a
veto.

### Interaction with terminal RHS and nested Names

For a Name inside the selected whole-side binding RHS, and for a Name at any
depth below a direct non-Name expected root:

- `exact_import_source` gives `source_referenced`;
- `import_ambiguous_runtime` and `no_import_fact` give `runtime_dependent`;
- no assignment RHS is traversed or substituted;
- no second binding hop, normalized literal, hash/equality participation, or
  `same_blob_literal_name` category is introduced.

Thus the same dotted/alias/star/order/branch/competition decision is used at all
three call sites.

## Exact outcome examples

The following are normative header outcomes for identifier `N` at one
consuming assertion:

| Same-scope header state | Outcome |
| --- | --- |
| one earlier direct `import N` | source-referenced |
| one earlier direct `import N.child` | source-referenced for `N` |
| one earlier direct `import package.child as N` | source-referenced |
| one earlier direct `from package import N` | source-referenced |
| one earlier direct relative `ImportFrom` alias projecting `N` | source-referenced |
| exact import only later | runtime-dependent |
| exact import only in a branch | runtime-dependent |
| exact import only in another scope | runtime-dependent |
| two exact imports projecting `N` | runtime-dependent |
| exact import plus any local competing binding for `N` | runtime-dependent |
| earlier star only | runtime-dependent |
| earlier star plus exact import | runtime-dependent |
| earlier branch-local star plus exact import | runtime-dependent |
| later star plus otherwise unique earlier exact import | source-referenced |
| no matching header | runtime-dependent |

The table states the import-header component and applies identically at all
three call sites. At terminal RHS/nested sites, every runtime row maps directly
to `runtime_dependent`. At the whole-side site, `no matching header` is the
`no_import_fact` state and may continue into the retained one-hop assignment
classifier; all other runtime rows are `import_ambiguous_runtime` and cannot.
Retained provenance-category differences remain unchanged.

## Exhaustive invented-only test matrix

The later focused test must use invented inline bytes only and retain every
G11X test not superseded by this header correction.

### Alias projection matrix

Prove exact projected identifiers and alias order for:

- unaliased simple `Import`;
- unaliased dotted `Import`, using only the first component;
- aliased simple and dotted `Import`;
- multi-alias `Import` with distinct projected identifiers;
- multi-alias `Import` with duplicate projected identifiers;
- unaliased and aliased `ImportFrom`;
- relative `ImportFrom` at multiple levels with and without module spelling;
- multi-alias `ImportFrom`;
- `ImportFrom` star producing no exact identifier;
- alias-list order and one-header-per-alias behavior.

### Order, branch, and scope matrix

For each exact import form above, prove:

- direct same-scope earlier import may be source-referenced;
- later-only import is runtime-dependent;
- imports in every listed control-flow body are branch-local and
  runtime-dependent;
- an earlier branch-local import never becomes exact source provenance;
- module/function/async-function/class direct bodies each use their own scope;
- nested/enclosing/sibling/cross-scope imports are runtime-dependent;
- decorators, defaults, annotations, bases, and class keywords create no import
  header;
- both direct-body and assertion occurrence order use the retained lexical
  ordering rather than line/column numbers.

### Competition matrix

Prove runtime-dependent for:

- duplicate earlier imports;
- one earlier and one later exact import;
- duplicate identifiers projected within one multi-alias statement;
- exact import plus earlier or later Assign/AnnAssign/AugAssign/NamedExpr;
- exact import plus unpack target, parameter, function, async-function, class,
  lambda, comprehension/generator, or other retained local binding;
- exact import plus branch-local exact import;
- one exact import plus any same-scope reassignment header.

Also prove unrelated identifiers do not compete and that the full-scope scan is
complete before classification.

### Star matrix

Prove:

- star creates no exact identifier header;
- earlier direct star makes every Name runtime-dependent;
- earlier branch-local star conservatively makes every Name runtime-dependent;
- earlier star plus exact import remains runtime-dependent;
- later star does not change an earlier assertion's unique exact import result;
- star in another scope has no effect;
- no module export set is imported or inferred.

### Three-call-site equivalence matrix

Run every projection/order/branch/competition/star case through:

```text
whole expected-side Name
terminal Name inside whole-side binding RHS
nested Name inside direct non-Name expression
```

The private import-header state must be identical at all three sites. Retained
public classification continuation and category behavior must still differ
exactly:

- imported whole-side Name is invalid and category-empty;
- terminal RHS Name is category-empty;
- nested direct Name leaves only the outer `literal_assertion` category;
- only a complete whole-side literal-assignment Name contributes
  `same_blob_literal_name`.

Tests must separately prove the shared three-state result is identical at all
three sites, while `no_import_fact` alone permits the whole-side assignment
continuation and maps to runtime at both terminal sites. Earlier star ambiguity
must veto that continuation; a later star must not.

Tests must also prove zero module/value execution, zero assignment-RHS traversal
for terminal Names, and no normalized value from any import header.

## Retained G11X and earlier pass clauses

G11Z changes none of the following:

- root-only top-level Name dispatch and terminal nested/RHS Name no-substitution;
- whole-side one-hop assignment RHS classifier and cycle prohibition;
- direct-expression exhaustive states and conflict-before-runtime-before-source-
  before-derived recursive precedence;
- nested Name exclusion from normalized values, dict/set hashability/equality,
  duplicate detection, set collapse, and name provenance;
- G11R Stage-5A/5B root binding, canonical path admission, ignored unbound/
  wrong-kind/noncanonical syntax, and admitted-graph sanitation;
- exact two owner imports, focused-test import separation, ten stages,
  positional-only API, metadata/result/group schemas, minimal results,
  zero/false maps, and post-return boundary;
- finite float, direct numeric unary, exact typed literal equality, 27/26
  locator inventory, shared `schedules`, merge, coverage, projection, privacy,
  and pure-owner versus later execution-owner/preflight/fixed-read separation.

G11Z changes no public field, terminal code, literal grammar, locator,
projection, metadata identity, fixed blob identity, or downstream evidence
requirement.

## Privacy, observability, and rollback

This document contains only exact committed research identities, abstract AST
header rules, fixed classifications, and invented-test requirements. It
contains no source/test content, frozen blob bytes, artifact/fixed-input value,
runtime literal, metric/sample row, chat/private identifier, prompt, URL,
secret, search evidence, or model output.

Current G11Z operations are exactly:

```text
committed G11X/G11Y research-document reads = 1 / 1
Git commit/parent/path/blob metadata checks = performed
existing source/test/frozen-blob reads = 0 / 0 / 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
manifest/development/selection/final operations = 0 / 0 / 0 / 0
Trellis context/spec reads or changes = 0 / 0
imports/compile/execute/pytest = 0 / 0 / 0 / 0
source/test/data changes = 0 / 0 / 0
staging/commit = 0 / 0
```

While uncommitted, rollback is deletion of this one G11Z candidate. The last
authoritative boundary remains committed G11Y fail closed.

## Candidate decision and corrected next gate

G11Z's candidate decision is:

```text
G11Y import-binding-header finding = closed
G11X nested no-substitution and other pass clauses = retained
module/value import or execution = forbidden
pure owner implementation authority = false pending check and anchor
fixed test content authority = false
```

G11Y failed, so the G11X document's previously anticipated `G11Z` anchor cannot
exist. This G11Z path is the required standalone correction. The corrected
topology is:

```text
G11Z standalone correction commit
  -> independent G11AA document and Git check
  -> separate G11AB correction anchor binding exact G11Z/G11AA commits and blobs
  -> fresh pure-owner implementation plus invented-only focused tests
```

G11AA must verify exact G11X/G11Y identities and lineage, one-path G11Z
ownership, per-alias projection, dotted/from/relative/star behavior, lexical
eligibility, branch-local and full-scope competition, three-call-site identity,
no-substitution retention, exhaustive tests, and all zero-access declarations.

Until G11AB is committed:

```text
G11Z authority = draft only
pure owner implementation = false
invented focused tests = false
Git execution owner implementation = unauthorized
fixed test metadata/content extraction = unauthorized
existing source/test/blob/artifact/context access = unauthorized
G12 = unauthorized
```

If an independent checker finds any undefined bound identifier, alias-count
ambiguity, order/branch/scope uncertainty, incomplete competition scan, star
runtime inference, cross-call-site difference, nested substitution regression,
or retained-clause contradiction, G11Z must fail closed and a new standalone
correction is required. No implementation fallback is permitted.
