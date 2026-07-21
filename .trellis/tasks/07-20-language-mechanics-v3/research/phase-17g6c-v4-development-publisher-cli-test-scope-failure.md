# Phase-17G6C V4 development publisher CLI test scope failure

## Event and conclusion

The fourth Phase-17G6 focused run returned `1 failed, 19 passed in 0.29s`. A newly added CLI outcome-stream test was
inserted before the original CLI inertness function had ended, so the original help, malformed-source, pending-source,
and sequence-subclass assertions executed while `publish_fixed_development` was monkeypatched to return an invented
failure outcome.

The production CLI correctly printed the monkeypatched status. The failed expectation belonged to the wrong test scope;
this was not a CLI implementation, source precedence, fixed-path inertness, receipt, or privacy defect.

## Correction

The original help/invalid/pending/sequence assertions are restored to `test_cli_streams_shape_help_and_pending_inertness`
with the real pending publisher. The new test contains only success and failure outcome stdout/return-code assertions
under its local monkeypatch.

No source code, public signature, CLI parser shape, status, stream contract, or error code changed.

## Capability and next gate

```text
fixed reads = 0
fixed outputs = 0
future operations = 0
focused command = exact publisher test only
```

Rerun the same target. Preserve this record independently; do not merge the two CLI test scopes again.

```text
failure record commit = pending
publisher source freeze = unauthorized
```
