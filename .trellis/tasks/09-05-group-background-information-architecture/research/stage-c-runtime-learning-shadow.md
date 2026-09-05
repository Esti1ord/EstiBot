# Stage C: Write-Only Runtime Learning

## Goal and hypothesis

Learn from accepted non-command group turns without adding reply latency or changing route results.

## Baseline and variable

The control is the existing OneBot route. The treatment adds only bounded asynchronous scheduling after transport deduplication, allowlist checks, archive acceptance, and command classification.

## Implementation

The coordinator has global and per-group capacity, one worker per group, bounded batching, provider timeout, content-safe observer outcomes, and bounded shutdown drain/cancel. Remaining queued candidates are cleared during shutdown. A timed-out `to_thread` transaction may finish in its worker thread; repository idempotency and transactions make that late completion safe, while the event loop records timeout and never retries the batch automatically.

## Safety and rollback

Commands, bot echoes, invalid turns, and credentials are filtered. Queue pressure drops learning work rather than delaying replies. `BACKGROUND_FACT_LEARNING_ENABLED=false` restores the pre-stage path and avoids lazy service/store initialization.

## Evidence and limitations

Runtime tests prove the scheduled result is not returned into OneBot routing, and cover busy admission, timeout, cancellation cleanup, provider error, storage error, and disabled imports. Production error and capacity rates still require observation after enablement.

The 2026-09-05 production smoke enabled the independent learning switch for the three active groups. The service remained active with zero restart-loop count, and the first completed real extraction stored observations asynchronously after the reply path had already continued. Content-safe administration reported one healthy lazily-created store with two retained facts and zero eligible facts; the other two stores remained missing until their first accepted learning turn, as designed. No identifiers or fact text were copied into this record.

After the immutable-frame retrieval completion was deployed, aggregate administration reported two healthy lazily-created stores, one still-missing store, four retained facts, one eligible fact, and zero queued learning candidates. This later snapshot supersedes only the initial counts; it does not alter the recorded first-smoke behavior or expose fact content.

## Commit and rollback point

The implementation is frozen at `e76e3c9145b7442c43b0036e018fd6d3d4ebae76`; the initial standalone research record is frozen at `e6e9f8b4a5710a9ee6f29b6812f3264c9f46f243`. `BACKGROUND_FACT_LEARNING_ENABLED=false` is the immediate runtime rollback; the implementation commit is the code rollback reference.

## Next gate

Enable retrieval Shadow only after write health, timeout/capacity rates, and store diagnostics are acceptable.
