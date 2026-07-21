# Phase-17F8C V4 fixture backend specification update

## Phase decision

The backend quality and error specifications now own the committed V4 fixture evidence, spent-publisher boundary and
historical artifact-reader exclusion rules.

## Scope

Updated only:

```text
.trellis/spec/backend/error-handling.md
.trellis/spec/backend/quality-guidelines.md
```

No owner, publisher, artifact, test, evaluator, runtime, model, search or QQ code changed.

## Recorded contracts

- exact pure-owner and publisher error orders;
- retained pre-receipt wrong-source failure versus successful terminal transaction;
- six fixed literal evidence identities at `adbd614a90b278ce9d964eb5c8a675dd72da953f`;
- permanently spent publisher with zero import/path/call/retry capability;
- sole exact-target historical reader and pre-import broad-collection skip;
- literal receipt/result/artifact/topology/schedule/isolation/privacy verification;
- development exclusion of the historical reader and V4 selection/final paths;
- fixture evidence claim boundary distinct from future mechanics effects.

## Evidence

```text
artifact regression implementation commit = 7870c55e61a19807dee89c6058cb65fb71bb0a62
artifact regression test blob = ffcc25085b1ff76cc06899d2437e36301a02b0ef
artifact regression check commit = 983b00a
focused artifact regression = 9 passed
fixed evidence diff from adbd614 = empty
publisher invocation after evidence = 0
```

## Privacy and rollback

The specification records aggregate identities and capability rules only. It contains no fixture literal, chat, QQ
identifier, prompt, URL, secret, private path or search evidence. A later evidence mismatch is retained and cannot
authorize relaxed expectations, artifact replacement or republishing.

## Next gate

Commit this spec update, then create a standalone Phase-17F9 fixture lifecycle completion audit binding the exact spec,
artifact regression and fixed evidence identities. Development evaluator protocol authoring remains unauthorized until
that audit commit.

```text
backend spec update commit = pending
fixture lifecycle completion audit = pending
development evaluator = unauthorized
```
