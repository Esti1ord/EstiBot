# Phase-17D20 V3 context publisher implementation

## Outcome

```text
publisher owner pre-commit blob = 8d0af7aec34b21edddf4fd196eecd7539794eb64
publisher test pre-commit blob = ef183da8d3514272f528f52f3f211218384d4f6c
temporary hostile tests = 22 passed
fixed publisher readiness = false
official targets absent = true
```

## Capability topology

The publisher is now the only owner that knows the fixed manifest/development basenames. The pure evaluator has no
filesystem entry。Fixed path flow is：

```text
attempt_started receipt durable
  -> publisher reads fixed manifest/development once
  -> pure evaluator byte API
  -> evaluation_completed
  -> result_intent
  -> no-replace result publication
  -> result_committed
```

Receipt/failure source is the external publisher source label. Result source is the pinned pure evaluator freeze commit
`7b9cd4e1497e57f932fca4aa4a3a6dc07ec4e954`。

## Implemented state machine

Success uses four exact hash-chained、domain-signed canonical JSONL events。Failure after durable sequence 0 retains a
signed failure artifact and appends `failure_committed` when receipt remains writable。Receipt fsync faults preserve an
explicit incomplete-receipt status rather than pretending the append did not occur。

No target is deleted or overwritten. Existing receipt/result/failure blocks evaluation before result factory invocation。

## Validation

Receipt validation reconstructs：

- exact schema/key/type/source/sequence/order；
- previous-line hash and event hash；
- domain signature；
- attempt flags/modes/target absence/input identities；
- operation counts and dual source binding；
- result identity equality across evaluation/intent/commit；
- prefix hash、mode/link/readback/fsync；
- terminal exclusivity and post-terminal rejection。

Failure validation pins stage、source、receipt prefix、result target state、operation/future-zero counts、false claims and
signature。

## Hostile test coverage

The 22 tests cover：

- exact success and second-call no-replace；
- receipt-before-factory durability；
- evaluation failure；
- result create/write/fsync/readback/validation faults；
- receipt append/fsync faults；
- failure create and failure-receipt faults；
- pre-existing receipt/result/failure；
- receipt truncation/reorder/post-terminal/deep re-signed mutation；
- failure future-count mutation；
- source-label hostile values；
- output-directory symlink and callback type；
- locked fixed public entry and static runtime/future-path denial。

## Counts and privacy

Successful evaluation event records：

```text
manifest open/read/decode = 1/1/1
development open/read/decode = 1/1/1
pure evaluator wrapper call = 1
internal core replay = 2
selection/final operation = 0/0
```

No raw exception、path、candidate、metric text、token、fact、URL、prompt or bootstrap trace enters receipt/failure。

## Authorization

The implementation commit does not authorize fixed execution. Required next steps：publisher independent check、anchor、
four-constant publisher freeze and dual-source fixed preflight。
