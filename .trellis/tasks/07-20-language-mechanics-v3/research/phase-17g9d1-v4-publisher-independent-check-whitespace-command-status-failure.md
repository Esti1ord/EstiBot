# Phase-17G9D1 publisher independent-check whitespace command status failure

## Event and conclusion

Phase-17G9D final documentation/context check completed implement/check uniqueness assertions, then stopped before fence、
whitespace and final scope output。The failing shell fragment was：

~~~text
set -e
git diff --no-index --check /dev/null <new G9D document> >/dev/null
code=$?
test "$code" = 1
~~~

For an untracked new file with ordinary content differences and no whitespace error，git diff --no-index correctly
returns status 1。Because set -e was active，the shell exited before assigning code or interpreting that status as the
expected success condition。

This is a checker command-control failure，not a G9D document whitespace、context uniqueness、source freeze、publisher
source/test、lifecycle、reconstruction、fixed-zero or privacy finding。No implementation or document content correction
is required。

## Baseline and observed evidence

~~~text
freeze commit = 328a29ed55ed53d7f61b8234a4c6955b5a1520f7
frozen source Git blob = 99bc5312cfd22708f5ee57fe76eac182ea5114dd
focused-test Git blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
G9D document = untracked independent-check record
implement G9A/B/C/G9/G9D uniqueness = 5 / 5
check G9A/B/C/G9/G9D uniqueness = 5 / 5
~~~

The command produced no whitespace diagnostic。Its only defect was using an expected nonzero result as a simple command
under set -e。

## Corrected checker design

The corrected checker handles the status explicitly：

~~~text
if git diff --no-index --check /dev/null <new document> >/dev/null; then
  fail because an untracked nonempty document should differ
else
  code=$?
  require code = 1
fi
~~~

It then continues to fence parity、tracked diff whitespace、source/test/spec zero-diff and final status assertions。

## Privacy, safety, rollback and next gate

~~~text
source/test/spec changes caused by failure = 0 / 0 / 0
real fixed publisher calls = 0
fixed Path construction = 0
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future operations = 0
~~~

Rollback only discards the faulty shell fragment。G9D evidence、freeze source/test identities and context additions remain
unchanged。After the corrected documentation check passes，G9D may retain this checker failure and proceed to the same
G10-only next gate。

~~~text
freeze implementation finding = false
G9D document finding = false
checker status handling correction required = true
publisher source/test change authorized = false
failure record commit/blob = pending
~~~
