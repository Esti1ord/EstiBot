# Phase-17G8D V4 publisher lifecycle-aware focused-test independent check

## Check goal, baseline, hypothesis and scope

本阶段对 committed Phase-17G8C test-only implementation 做 post-commit 独立检查。Hypothesis 是：若 focused
test 对 pending/mixed/malformed/frozen 都显式安装四个 publisher identities 加 exact false authorization，并把
frozen CLI dispatch 在 main 前替换为 fake public call，则同一 focused test 不再依赖 module base，也不会在未来
source freeze 后触碰真实 fixed Path。

Exact baseline：

~~~text
test-only implementation commit = c722786a224f6557f52f015e05fc16d43ec6b5e1
implementation parent / G8B anchor commit = 258cf2798a994a635c96466a955c6130803309e1
publisher source Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
lifecycle-aware focused-test Git blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
Phase-17G8C implementation-record Git blob = 9688ef185a6a64a7c10153c54f82b4bafac3062a
Phase-17G8B anchor Git blob = 151be0280c0f95bf9a20dc6e3e396485cad77c0a
Phase-17G8AA independent-check Git blob = d91dd5bec56d2cd748c4feff8c18ab1c4f653680
publisher source identities = four exact zero expressions
FIXED_DEVELOPMENT_AUTHORIZED = exact built-in False
~~~

Scope 只含 committed test diff、G8A/G8AA/G8B/G8C contracts、exact publisher source/test、focused pytest、named
py_compile、AST/import/capability scan 和 imported-module hostile lifecycle state。没有修改 source/test/context/spec，
没有调用真实 frozen public publisher、fixture publisher、artifact regression 或 fixed/future reader。

## Commit scope and source-state audit

Implementation commit changed exactly：

~~~text
M tests/test_language_mechanics_v4_development_publication.py
A phase-17g8c-v4-publisher-lifecycle-aware-focused-test-implementation.md
~~~

Publisher source is byte-identical to corrected accepted commit fea0535... and blob e6e28b...。Parent、implementation
commit 与 current worktree source均保持四个 zero expressions和 exact False。No production import、API、
governance map、event/receipt/failure schema、operation count、error precedence、filesystem/inode contract、CLI branch
or private publisher behavior changed。

The focused-test diff only adds：

- exact four-name tuple、explicit pending/frozen tuples；
- narrow _install_publisher_lifecycle helper；
- lifecycle-dependent tests改用 helper；
- pending valid-source CLI的 Path/evaluator guards；
- frozen CLI在调用 main 前安装 lifecycle并 monkeypatch fake public call；
- removal of the obsolete authorization=True mutation。

No canonical invented inputs、transaction fixtures、receipt/failure assertions、fault topology or capability allowlist
was weakened。

## Explicit lifecycle and module-base independence audit

_install_publisher_lifecycle only accepts the test monkeypatch plus four identities。It uses strict zip to assign exact
four publisher constant names and always assigns exact built-in FIXED_DEVELOPMENT_AUTHORIZED=False。It exposes no Path、
reader、writer、callback、repository、environment or generic options seam。

Four lifecycle classes are explicit five-field states：

~~~text
pending = 0 / 0 / 0 / 0 + False
mixed = nonzero / 0 / 0 / 0 + False
malformed = nonzero / nonzero / nonzero / uppercase-nonconforming + False
frozen invented = four distinct nonzero lowercase-40 values + False
~~~

Pending/mixed/malformed public calls occur only after their own helper call and with Path/evaluator replaced by immediate
assertion failures。Frozen readiness is asserted without invoking public fixed publication。CLI help、invalid shape and
uppercase source remain legitimately lifecycle-independent because they stop before readiness。

The imported-module hostile check additionally installed every state over the current pending module and proved：

- pending/mixed/malformed valid source returns exact study_v4_publication:source without Path/evaluator；
- frozen state makes _publisher_ready() true；
- frozen CLI calls only a fake publish_fixed_development installed before main；
- Path、evaluator and private transaction were simultaneous assertion failures during frozen CLI；
- all five module values restored to four zeros plus exact False after each patch context。

Therefore expected behavior is independent of the import-time source lifecycle。

## Public-call and temporary-transaction boundary

Independent AST ownership analysis found only two direct real public call sites：

1. Python-binding rejection with forbidden invented_path keyword；the function body cannot execute；
2. pending/mixed/malformed source-gate test with all five values explicit and Path/evaluator forbidden。

Frozen status-stream tests use two monkeypatch replacements of publish_fixed_development before their two main calls。
No frozen focused case calls the real public publisher。

All 14 direct _publish_in_directory call sites are owned by _successful_transaction(directory) or test functions with
a tmp_path fixture。Their first arguments are only directory、tmp_path or intended/link/target paths derived inside
that temporary root。All _successful_transaction callers pass tmp_path。The test contains no repository fixed fixture
path、fixture publisher or artifact-regression capability token。

## Tests, static checks and checker failure retention

Exact focused target：

~~~text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_development_publication.py
34 passed in 0.36s
~~~

Named checks：

~~~text
named py_compile = pass, publisher source + focused test
corrected named AST/import/capability scan = pass, 2 / 2 files
private transaction call ownership = pass, 14 / 14 tmp-rooted
pending/frozen lifecycle ordering = pass
independent lifecycle hostile source-state validation = pass
real fixed Path/publisher/private transaction calls in hostile validation = 0 / 0 / 0
publisher source/test current identities = e6e28b... / cae6de0..., pass
source four placeholders + exact False = pass
implementation diff whitespace check = pass
~~~

The first independent AST checker incorrectly hard-coded 12 private calls and reported the actual 14 call lines after
pytest passed。Phase-17G8D1 retains this checker-oracle failure。The corrected checker validates call ownership and
argument origin instead of an incorrect count constant；it found no implementation/test blind spot, so source/test were
not modified and no G8D implementation correction was required。

No broad pytest、real fixed public publisher、fixture publisher、artifact regression、fixed/future reader or repository
publication command ran。

## Privacy, safety, observability and rollback

~~~text
real fixed publisher calls = 0
fixed Path construction = 0
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
fixture publisher/artifact regression imports or calls = 0 / 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
source behavior changes = 0
~~~

All runtime evidence used invented aggregate bytes、pytest temporary directories or fake status-only outcomes。No raw
chat、private identifier、prompt、URL、secret、search evidence、model output or fixed artifact content was recorded。

Accepted rollback after this check is exact test-only implementation commit
c722786a224f6557f52f015e05fc16d43ec6b5e1 with source/test pair e6e28b... / cae6de0...。Rollback to baseline test
69bd3e... is historical correction reproduction only and cannot authorize the future corrected freeze。Attempted source
blob 144a938... and old G8 tuple remain forbidden。

## Limitations and next gate

This check proves only focused invented lifecycle behavior and the absence of fixed capability in the checked test
surface。It does not authorize publisher source freeze、real fixed publication、dual-source preflight or future access。

The only next phase is a separate Phase-17G8E corrected implementation documentation anchor。That anchor must bind
implementation commit c722786...、unchanged source blob e6e28b...、new test blob cae6de0...、G8C/G8D evidence and
G8D1 retained checker failure。Only after G8E commits may a new source-only exact four-value freeze be considered；
authorization must remain false。

~~~text
test-only implementation independent check = passed
implementation/test blind spot = false
publisher source change = unauthorized
publisher source freeze = unauthorized before G8E
fixed development execution = unauthorized
independent-check commit/blob = pending
~~~
