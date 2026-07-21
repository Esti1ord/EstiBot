# Phase-17G6B V4 development publisher write-count and durable-failure test

## Event and conclusion

The second Phase-17G6 focused run produced `3 failed, 15 passed in 0.29s`. Two bounded issues remained after the G6A
correction:

1. short-write and one-interruption recovery completed the actual result write and fsync, but the prospective operation
   counter still recorded `result_fsync_calls=0` solely because the private fault stage name was `result_write`;
2. the hardlinked invented input test expected a public `input` exception after `attempt_started` was already durable,
   whereas the receipt-first protocol requires a retained terminal failure outcome at `input_read`.

The filesystem implementation correctly rejected the hardlinked input and the exact writer correctly completed bounded
short/interrupted writes. The failures were operation accounting and test-oracle errors, not fixed-data access or a
substantive evaluator result.

## Exact corrections

- A recovered `short_once` or `eintr_once` result write now records the subsequent successful fsync as one call. A zero
  write or unrecovered write failure still records no completed later fsync.
- The hardlink test now validates the actual terminal failure receipt/failure bytes and exact `input_read` stage instead
  of demanding a pre-receipt exception after the durable attempt boundary.

No write is retried as a new transaction. The exact writer continues only within the same file descriptor and same
bounded write loop. No receipt, result, or failure target is deleted or replaced.

## Capability and privacy

```text
fixed manifest/development reads = 0 / 0
repository fixed outputs = 0
future partition operations = 0
spent publisher imports/calls = 0 / 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
```

All effects used invented bytes and pytest temporary directories. No sensitive runtime data or fixed artifact content
was observed or recorded.

## Next gate

Rerun the same exact focused publisher target. Any further material failure receives another standalone record; do not
broaden pytest or weaken receipt-first failure preservation.

```text
failure record commit = pending
failure record Git blob = pending
publisher source freeze = unauthorized
fixed development execution = unauthorized
```
