# Phase-17G8C V4 publisher lifecycle-aware focused-test implementation

## Phase goal, hypothesis, scope, and authorization

This phase implements the test-only lifecycle correction authorized by committed Phase-17G8B anchor
`258cf2798a994a635c96466a955c6130803309e1`。The goal is to make focused publisher evidence independent of the
publisher module's import-time placeholder/frozen state while preserving the invented-only and fixed-Path-zero boundary。

Hypothesis：if every lifecycle-dependent case installs all four publisher implementation identities plus exact built-in
`FIXED_DEVELOPMENT_AUTHORIZED=False`, the focused test remains safe and deterministic before and after a later source
freeze。Pending/mixed/malformed public cases should stop before Path/evaluator；frozen CLI behavior should use only a
monkeypatched public call；transactions should continue through temporary private seams。

Authorized executable scope：

```text
tests/test_language_mechanics_v4_development_publication.py
```

Publisher source、context、spec and existing research documents were not modified。This standalone record is the only
new non-executable path。

## Baseline, variables, and experimental conditions

```text
accepted publisher implementation commit = fea0535c9a4c0e54cc9c1586ff449df4e5f3831b
publisher source Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
baseline focused-test Git blob = 69bd3ed489862751685523592eaeffcfb5c9aa42
G8B authorization anchor commit = 258cf2798a994a635c96466a955c6130803309e1
publisher identities in source = four exact zero expressions
FIXED_DEVELOPMENT_AUTHORIZED in source = exact False
```

The sole changed executable variable was lifecycle setup：implicit module base became explicit per-case monkeypatch。
Four conditions were retained：

```text
pending = four explicit zeros + False
mixed = at least one explicit nonzero identity and one zero + False
malformed = four explicit assignments with one uppercase/nonconforming identity + False
frozen invented = four explicit distinct nonzero lowercase-40 identities + False
```

Outcome variables were public source failure before Path/evaluator、readiness truth in frozen invented state、CLI
stdout/stderr/return code and unchanged temporary transaction behavior。

## Implementation changes and design decisions

The focused test now defines a narrow `_install_publisher_lifecycle` helper。It assigns the exact four named publisher
identity constants and always assigns exact `False` authorization。It has no path、reader、writer、callback、environment、
repository or generic options seam。

Direct lifecycle coverage now uses the helper for pending、mixed、malformed and frozen states。The valid-lowercase-source
pending CLI assertion creates its own monkeypatch context, installs all four zero identities plus `False`, and replaces
both `Path` and the evaluator wrapper with immediate assertion failures before calling `main`。A passing source result
therefore proves readiness inertness and not an incidental fixed-path error。

Frozen CLI success/failure status coverage explicitly installs four invented nonzero identities plus `False`, then
monkeypatches `publish_fixed_development` before invoking `main`。The real frozen public publisher is never called。
Private transaction coverage remains unchanged and continues to use `_publish_in_directory(tmp_path, ...)` with invented
canonical inputs and bounded private fault plans。

The prior test mutation that temporarily set authorization to `True` was removed。G8A/G8AA/G8B define all four corrected
lifecycle classes with exact false authorization；readiness behavior for the authorized frozen invented state remains
directly asserted。

## Tests, commands, and results

The only pytest target was：

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_development_publication.py
```

First corrected run：

```text
34 passed in 0.42s
material focused-test failures = 0
G8Cx failure record required = false
```

Named static checks：

```text
named py_compile = pass, publisher source + focused test
named AST/import/capability scan = pass, 2 / 2 files
named lifecycle-state static assertions = pass
publisher source blob assertion = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6, pass
publisher source worktree diff = empty, pass
focused-test tracked git diff --check = pass
Trellis implement context validation = 129 / 129
Trellis check context validation = 129 / 129
new focused-test working Git blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
```

The lifecycle static checker parsed the test and proved the five-field helper、pending CLI Path/evaluator guards and
ordering、frozen CLI explicit lifecycle plus fake publisher ordering, and the bounded count of real public publisher call
sites。The import/capability scan found no new network、process、thread、dynamic import、fixture publisher or historical
artifact-regression capability。

## Privacy, safety, observability, and fixed-zero boundary

```text
real fixed publisher calls = 0
fixed Path construction = 0
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
fixture publisher/artifact regression imports or calls = 0 / 0
future partition operations = 0
publisher source behavior changes = 0
```

Tests used invented aggregate bytes and temporary directories only。No chat、private identifier、nickname、prompt、URL、
secret、search evidence、model output or fixed artifact content was recorded。CLI output remains status/error only。

## Rollback, limitations, and next gate

Before commit, rollback restores only the focused test to blob `69bd3ed489862751685523592eaeffcfb5c9aa42` and removes
this standalone record；publisher source remains `e6e28b...` throughout。No source rollback is required。

This implementation proves only focused invented behavior。It does not authorize publisher source freeze、real fixed
publication or future partition access。The implementation commit does not yet exist, so exact commit identity and the
record commit/blob remain pending rather than guessed。

The next gate after a test-plus-record commit is a separate post-commit independent check that binds：

```text
test-only implementation commit = pending
publisher source Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
lifecycle-aware focused-test Git blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
implementation record commit/blob = pending
publisher source freeze = unauthorized
fixed development execution = unauthorized
```
