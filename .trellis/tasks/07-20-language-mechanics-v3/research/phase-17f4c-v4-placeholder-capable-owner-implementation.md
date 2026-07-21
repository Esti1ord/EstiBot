# Phase-17F4C V4 placeholder-capable owner implementation

## Phase decision

V4 pure fixture owner now supports the protocol-required two-stage implementation identity state while retaining all
previous authored fixture mechanics.

    pending = four zero-40 identities + authorization false
    frozen = four nonzero lowercase-40 identities + authorization false
    mixed/authorization true = fixture_v4:upstream

No publisher, fixed path, artifact, receipt, development evaluator, selection or final capability was added.

## 一、Authorized changes

Source additions:

- four implementation identity constants, initially exact zero-40；
- FIXED_PUBLICATION_AUTHORIZED exact False；
- private identity-state owner；
- six VerifiedUpstreamContract fields；
- manifest upstream identity binding。

Test additions:

- lifecycle-aware pending/frozen/mixed/uppercase/subclass/authorization checks；
- pending/frozen full-byte inequality；
- partition non-identity projection equality；
- frozen manifest state mirror；
- authorization remains false。

Authored banks、360-case topology、2160 candidates、conditions、schedules、style/context mechanics、schemas、
domains、canonical policy and predecessor boundaries are unchanged.

## 二、Upstream correction

    correction commit = e3d0518504ea35328882cfe50a9414a7c817201c
    correction blob = f319f41b217bc6542bfa70564a8ef015d48ac06b
    correction anchor = 5df4232d85c7a7cf31c89ae9ce896ab0903a47be
    correction anchor blob = a9985ab7d7c2c3be7dad20ab1a1df6a041d27b22

Prior pure owner implementation and check remain retained historical identities.

## 三、Identity-state behavior

The owner validates authorization as exact built-in bool False before state classification.

Pending accepts only four exact built-in zero-40 strings. Frozen accepts only four exact built-in lowercase 40-hex
nonzero strings. Any mixed state, subclass, uppercase, malformed length/type or authorization true fails before
partition construction.

VerifiedUpstreamContract records:

    fixture_implementation_commit
    fixture_implementation_owner_blob
    fixture_implementation_test_blob
    fixture_implementation_anchor_commit
    fixed_publication_authorized
    implementation_identity_state

All partition and manifest payloads therefore bind the lifecycle state through existing deterministic canonical rebuild.

## 四、Byte and construct isolation

Pending and invented-frozen renders intentionally have different full canonical bytes because upstream identities and
top-level signatures change.

Tests remove only partition upstream_identities and top-level replay signature, then require the remaining projection to
be byte-equivalent as a JSON tree. This proves the lifecycle change does not alter cases, candidates, source banks,
contexts, schedules, styles, zero counts or false claims.

No fixed hash is recorded in this phase. Pending bytes are implementation-test material only.

## 五、Verification

Exact positive allowlist:

    ./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_fixture.py

Result:

    22 passed in 9.69s

The increased runtime comes from one additional pending/frozen full in-memory render comparison. No filesystem write or
fixed reader was introduced.

## 六、Privacy and worktree

Predecessor future reads and all external/runtime/private counts remain zero. User-owned chat_archive, README, runtime,
environment example and task draft changes remain outside this implementation and will not be staged.

## 七、Next gate

This implementation must be committed and then checked against exact committed blobs. A new implementation anchor must
bind that commit/blob/test/check before four-value source freeze.

    implementation commit = pending
    owner blob = pending
    test blob = pending
    source freeze authorized = false
    publisher authorized = false
