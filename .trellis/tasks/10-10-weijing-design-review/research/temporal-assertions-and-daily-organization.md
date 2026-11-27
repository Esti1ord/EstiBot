# Temporal assertions and incremental organization

## Goal and scope

Implement the user-approved memory design: atomic propositions with separate
entity identity, predicate/object types, polarity, valid time, place, epistemic
nature, evidence, inference dependencies and confidence basis. Retrieval decay
must not erase historical truth or turn uncertain claims into observed facts.
This directly improves grounded recall; participation and persona are unchanged.

The baseline is the existing dirty working tree with schema-v1 background facts,
semantic extraction, group-local history tools and existing usage accounting.
Previous unrelated changes are preserved. No commit has been created.

## Implementation completed in source

- `memory_assertions.py`: strict JSON contracts, duplicate-key rejection, typed
  extensible predicate definitions, explicit nullable time/place fields,
  rule assumptions, atomic asserted/derived/hypothesis records and prompt rules.
- Existing background-fact SQLite owner migrates additively to v2. Validate exact
  v1 source before transaction; validate v2 before advancing/committing. Existing
  observations are retained, v1 read-only backup remains supported.
- `memory_assertion_repository.py`: transactional records, rules, predicates,
  dependencies, job/checkpoint state, evidence quotation/account checks,
  premise confidence bound, inference time checks and root deduplication.
- Freshness decays retrieval priority, not confidence or retained historical
  existence. Date filters use valid time. Old records stay available to explicit
  historical queries. Unknown dates are not silently converted to current dates.
- Corrected/retracted premises invalidate descendants. Retraction requires new
  specific quoted evidence and records its provenance. Forgetting scrubs the
  selected proposition and dependent bodies, retaining claim-level tombstones.
  Unrelated propositions sharing a message remain intact. Subject forgetting
  has a durable subject tombstone. Archive/episode exclusions apply on every read.
- `query_facts` joins native answer tools, with keyword/person/predicate/date
  queries. Premise IDs can be queried as keywords; original message IDs support
  `query_history`. Existing administrative lifecycle/export/backup owners apply.
- Local prompt projection combines new assertions with remaining legacy context
  budget, weights current participants, and falls back to legacy facts on error.
- `memory_organization.py` prepares local archive batches and applies supplied
  plans/checkpoints atomically. It has no model client, provider callback or
  scheduler worker. It rechecks deletion before apply and rejects stale progress.
- `memory_organization` accounting purpose is reserved; no paid request was made.

## Approval boundary and unfinished work

Automatic approval review rejected the proposed nightly all-group archive-to-model
processing, citing insufficient destination-specific authorization for bulk raw
history. A follow-up review considered the later uniform-group authorization and
still rejected it. The user was asked asynchronously for explicit permission to
process each group's local originals separately with the configured model API.
That confirmation is pending. No workaround or alternate external destination is
used. The implemented organization owner is purely local.

Remaining after confirmation: attach the configured model runner, independently
account its usage, wire daily scheduling/startup catch-up/shutdown, validate those
paths with invented fixtures, back up live databases, deploy and check readiness.
No production restart, database migration or bulk provider call has occurred.

Two earlier rejected edit approaches were replaced safely: explicit patches and
temporary-database migration tests replaced batch text rewriting; claim-level
deletion replaced the proposed overbroad source-level tombstones.

## Verification

Tests use invented entities and temporary stores exclusively. Focused suites
cover strict parsing, schema migration and rollback, exact-source rejection,
backup preservation, duplicate evidence, historical retention/date filtering,
cross-group mismatch, cyclic premises, unknown-time inference, hypothesis bounds,
correction/retraction provenance, dependency deletion, shared-source preservation,
subject tombstones, native query schemas, local input/application, empty archives,
archive exclusion changes, durable checkpoint compare-and-swap and schedule dates.

An initial combined regression run passed 181 tests before the additional local
organization and retraction cases. A subsequent focused set passed 157 tests;
final consolidated results are recorded after the final run below.

Final consolidated run: **191 passed in 13.21 seconds** using
`venv/bin/python -m pytest -q` across assertion/organization, background facts,
memory tools, authenticated admin, uniform-group memory, native answers, history
runtime/query and model-usage modules. `git diff --check` passed for the modified
shared files. A deleted descendant also stays deleted after later parent
invalidation; retained legacy summaries cannot turn into quoted originals and
follow their legacy lifecycle owner. These are temporary/offline checks, not a
claim of production inference quality or a live nightly run.

Limitations: inference quality is still a semantic-model responsibility, scores
are not calibrated truth probabilities, legacy summaries have no invented quote,
and the nightly remote/runtime path is not implemented or deployed yet.

## Rollback and next gate

There is no production data change to roll back. To undo source changes, remove
the new assertion/organization modules and restore only this change's hunks in
shared files; never reset the dirty working tree. Before eventual production
migration, use the repository's whole-store SQLite backup. A v1 backup must be
restored with the matching old code, not opened writable by an old schema owner
after a v2 migration. Preserve failed migration evidence and do not recreate a
corrupt database.

The next gate is the explicit remote-processing confirmation, followed by runtime
tests and a backed-up deployment. Do not describe the daily job as operational
until that gate and health checks have passed.
