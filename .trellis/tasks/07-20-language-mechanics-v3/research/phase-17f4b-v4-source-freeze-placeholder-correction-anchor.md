# Phase-17F4B V4 source-freeze placeholder correction anchor

## Anchor decision

    correction commit = e3d0518504ea35328882cfe50a9414a7c817201c
    correction pre-anchor blob = f319f41b217bc6542bfa70564a8ef015d48ac06b
    prior implementation anchor = 49cd1010650937d7c24b6f5787add956cbbcaf8f
    prior implementation anchor blob = 654ecf226d9f4c0836c967cc79fe7f5045d76653

本 anchor 提交后，只授权 placeholder-capable pure owner implementation 和 lifecycle-aware focused tests。
Source freeze、publisher、fixed artifact publication、development evaluator、selection 和 final 仍未授权。

## 一、Authorized source changes

允许修改：

    qq_hermes_bridge/language_mechanics_v4_fixture.py
    tests/test_language_mechanics_v4_fixture.py

允许新增：

    phase-17f4c-v4-placeholder-capable-owner-implementation.md
    phase-17f4d-v4-placeholder-capable-owner-independent-check.md
    phase-17f4e-v4-placeholder-owner-implementation-anchor.md

Source 只可增加 correction 中冻结的五个 constants、identity-state owner、VerifiedUpstreamContract fields 和
lifecycle-aware validations。不得修改 authored source banks、schedule assignments、topology、schemas、
domains、condition realization、privacy fields 或 canonical policy。

## 二、Exact pending state

Implementation commit 必须保持：

    four implementation identity constants = exact zero-40
    FIXED_PUBLICATION_AUTHORIZED = exact False
    implementation_identity_state = implementation_pending

Tests 可用 monkeypatch 注入 invented nonzero 40-hex，验证 frozen shape；不得读取 Git 或生成 fixed files。

## 三、Positive allowlist

    ./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_fixture.py
    ./venv/bin/python -m py_compile \
      qq_hermes_bridge/language_mechanics_v4_fixture.py \
      tests/test_language_mechanics_v4_fixture.py
    git diff --check
    python3 ./.trellis/scripts/task.py validate \
      .trellis/tasks/07-20-language-mechanics-v3

禁止 broad test root、artifact reader、publisher 和 predecessor future reader。

## 四、Required independent checks

- pending/frozen/mixed/authorization state；
- pending/frozen non-identity projection equality；
- pending/frozen full-byte inequality；
- manifest mirrors state；
- exact source/test committed blobs；
- no new filesystem/CLI/import capability；
- retained Phase-17F2A/2B histories；
- user chat_archive worktree paths excluded。

## 五、Next gate

Placeholder-capable implementation 和 independent check 分别提交后，必须创建新的 implementation
documentation anchor。只有该 anchor 才能授权 four-value constants-only source freeze。

    correction anchor commit = pending
    correction anchor blob = pending
    source freeze authorized = false
    publisher authorized = false
