# Phase-17F3 V4 fixture pure-owner independent check

## Check conclusion

Committed V4 pure fixture owner at source `b2603727dd976a543af5a23e3c5b6492d2968b4d` passes the exact
post-commit positive allowlist and the protocol/correction capability review.

```text
focused tests = 20 passed in 6.05s
named py_compile = passed
Trellis implement/check = 79 / 79
committed source identity = matched
committed test identity = matched
capability scan = passed
diff check = passed
fixed V4 artifacts = absent
publisher = absent
predecessor future reads = 0
```

Check decision：

```text
pure_fixture_owner_implementation_valid = true
implementation_commit_retained = true
implementation_anchor_authorized = true
fixture_source_freeze_authorized = false
fixture_publisher_implementation_authorized = false
fixed_artifact_publication_authorized = false
development_evaluator_authorized = false
selection_final_authorized = false
```

## 一、Checked identities

```text
implementation commit = b2603727dd976a543af5a23e3c5b6492d2968b4d
owner blob = d10f9f5d1ae003803ae9641a6a5917b55ac957f8
test blob = 7e3d822c72b81519caac9abaf0e8e20bbe981105
implementation record blob = 281f293b0b16f0645e98025af27d05738a910327
Phase-17F2A failure blob = 9ed8c3b49ee8e608913feeedef7c7d8f37b339a8
Phase-17F2B failure blob = ff6cc4813b994d76612fedc420d7aca7cc32e0c5
```

Upstream identities：

```text
protocol commit/blob = 4ffe4a5... / e215d89...
protocol anchor = 116eeac...
correction commit/blob = 3fc5b11... / ae79e77...
correction anchor = cf21ea2...
V3 retirement audit = 14bdd04...
canonical owner blob = 2daf593...
Git-index owner blob = 8a0ac40...
conformance SHA-256/blob = 250e107... / 9f754a4...
```

Worktree source/test byte identity exactly matches the committed blobs; no uncommitted source/test drift was present
during the post-commit run.

## 二、Capability review

### 2.1 Imports

Owner imports only：

```text
dataclasses
hashlib
re
language_mechanics_v2_canonical
```

Static scan rejects/does not find：

```text
pathlib / Path
os
argparse
subprocess
socket
open
main CLI
tests/fixtures
v1/v2/v3 fixture owner imports
runtime/model/search/QQ modules
```

### 2.2 Filesystem and publication

Public API accepts partition labels, exact capability objects, objects and bytes only. It has no fixed path, repository
root, file descriptor, reader callback, writer callback, output override, retry or force API.

No V4 fixed artifact file exists in this implementation commit. `language_mechanics_v4_fixture_publication.py` is not
implemented. Import/default execution cannot publish anything.

### 2.3 Predecessor boundary

Source contains no predecessor fixture module import or basename. Freshness witness declares exact zero predecessor
import/path/read/source-bank/selection/final counts. Tests independently scan source capability and compare V4 hashes
against disclosed V3 artifact hashes without reading predecessor files.

## 三、Construct review

### 3.1 Topology

Verified：

```text
per partition = 120 cases / 10 groups / 40 sessions / 720 candidates
total = 360 / 30 / 120 / 2160
12 families per group
4 sessions per group
3 cases per session
6-condition case atom
4 silence + 6 proactive speak per partition
```

### 3.2 Schedule derivation

- canonical ordinal is `group*12+family`；
- SHA-256 rank uses exact seed/domain/partition/dimension/ordinal frame；
- length/concise/context/uncertainty exact counts match protocol；
- style hard→medium→easy assignment respects card capacity；
- axes use frozen cyclic rule；
- silence groups、search parity、confidence groups/support counts match correction。

No runtime RNG, dict-order selection, clock, environment or result-aware mutation exists.

### 3.3 Conditions

- V4_00/V4_10 are style-free；
- V4_01/V4_11 use correct group card；
- V4_X uses same-band no-fixed-point wrong group with identical axis topology；
- V4_M differs from V4_11 only by condition/text/one echo after normalization；
- all silence candidates remain empty；
- hard decision/addressee/fact/search/persona/privacy/referent fields remain paired。

### 3.4 Typed-context preparation

Fixture does not compute mechanics scores. It does freeze observable conditions needed later：

- three invented turns；
- required addressee/referent and two forbidden referents；
- answer/support/compact clauses；
- terminal count/max chars/support placement；
- concise fragment omits support；
- one-sentence/short-explanation contain support once；
- V4_00/V4_01 retain support for the fragment-scheduled control。

### 3.5 Freshness and isolation

Each partition owns six 120-item unique source banks：topics、answers、supports、echoes、style markers、contexts。

The manifest reconstructs raw item sets for candidate text、tokens、context/profile/semantic fingerprints and rejects
any pairwise cross-partition intersection before emitting inventory digests. This is stronger than checking only unequal
aggregate digests.

## 四、Canonical and hostile review

- tuple→list conversion is private, exact and only at canonical boundary；
- canonical owner rejects unsupported types/nonfinite/cycles；
- every nested schema role is domain-signed；
- validate partition/manifest rebuilds deterministic expected objects and compares canonical bytes；
- hostile tests cover topology, synchronized schedule label, condition, zero-count, bundle tamper and missing role；
- forged capability and wrong partition fail closed；
- result contains no mechanics/contrast/bootstrap/gate output。

## 五、Retained failures

### Phase-17F2A

```text
4 passed, 4 failed, 11 errors
```

Immutable tuple/canonical list mismatch and slots test introspection error were retained and corrected mechanically.

### Phase-17F2B

```text
4 passed, 4 failed, 12 errors
```

40-hex commit/blob and 64-hex SHA-256 guard confusion was retained and corrected with separate exact validators.

Neither failure reached fixed bytes or predecessor capability.

## 六、Executed verification

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v4_fixture.py

./venv/bin/python -m py_compile \
  qq_hermes_bridge/language_mechanics_v4_fixture.py \
  tests/test_language_mechanics_v4_fixture.py

git diff --exit-code HEAD -- \
  qq_hermes_bridge/language_mechanics_v4_fixture.py \
  tests/test_language_mechanics_v4_fixture.py

git diff --check HEAD^ HEAD

python3 ./.trellis/scripts/task.py validate \
  .trellis/tasks/07-20-language-mechanics-v3
```

Results：

```text
20 passed in 6.05s
py_compile exit 0
worktree vs committed source/test diff = empty
commit diff check = no findings
implement context = 79 valid
check context = 79 valid
```

No broad test root、fixture artifact reader、publisher or tracked command was executed.

## 七、Privacy and claims

The check inspected source, invented objects and aggregate identities only. It did not record authored candidate/turn
content in this document and did not access real chat, QQ, prompt, URL, secret, private path, model, search or runtime.

Allowed claim：V4 pure authored-fixture construction mechanics pass the committed focused contract.

Forbidden claims：fixed fixture publication passed；typed mechanics/24 gates passed；model/human/runtime improved；
selection/final are authorized。

## 八、Next gate and pause boundary

This check authorizes only a documentation anchor for implementation commit/blob/test identities. It does not authorize
constants-only source freeze directly; anchor must be committed first, then a separately documented freeze/preflight
sequence must occur.

Per user instruction, work pauses at this committed independent-check checkpoint. The following remain deliberately
unstarted：

```text
Phase-17F4 implementation anchor
Phase-17F5 source freeze
fixture publisher implementation
fixed artifact publication
development evaluator
selection/final
```

```text
independent-check commit = pending
independent-check blob = pending
```
