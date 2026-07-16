# Main Delta Report: `31cc126` to `3025017`

## 中文结论摘要

与上一次作为研究基线的 main（`31cc126`）相比，当前功能目标
`3025017` 主要完成了两类改进：

1. 新增离线 A5 群聊参与决策挑战器。在原有 A4 规则之外，显式判断机器人此刻
   更像是帮助者、玩笑同伴、陪伴者、观察者，还是无法判断，并加入“机器人刚被
   拒绝参与”这一强静默信号。它的目标不是让机器人多说话，而是减少在单人连续
   发言、封闭对话或明确拒绝之后仍然插话的助手式行为。
2. 修复直接回复链路中的“误报生成失败”。过去模型已经生成可用内容、但只因
   自然度软规则未通过时，仍可能把固定失败提示发给用户。现在系统会在最多两次
   模型调用的原预算内，优先恢复安全候选回复，并阻止模型回显固定失败提示；真正
   需要发送失败提示时，也不会再把它写进普通群聊上下文。

从代码规模看，精确比较区间共包含 6 个提交、27 个文件、1,800 行新增和 65 行
删除。排除 Trellis 任务及工作日志后，产品代码、测试夹具和项目文档共涉及 16 个
文件，新增 1,412 行、删除 63 行。

主要效果如下：

- A5 在 15 条开发样本和 15 条留出合成样本上都保持召回率 `1.0`；留出集精确率
  从 `0.8333` 提升到 `1.0`，高风险误发言率从 `0.1667` 降到 `0.0`。但该提升只
  来自纠正一个高风险错误，且聚类 bootstrap 区间包含零，因此只能说明方向值得
  继续验证，不能声称已获得统计显著或真实群聊泛化效果。
- A5 目前严格保持为离线研究模块，尚未接入在线运行时，不会改变真实群聊中的
  主动发言行为。
- 直接回复恢复修复已经位于现有运行时代码路径中：在存在安全生成文本时，更少
  错误显示“生成失败”；模型若回显失败提示，只会进行一次有界重试；真实失败提示
  不再污染后续对话上下文。服务在本次核查中只做了只读状态确认，没有重启，因此
  本报告不把代码存在等同于一次新的部署事件。
- 在目标提交上重新验证：相关专项测试分别为 `103 passed` 和 `85 passed`，完整
  测试套件为 `1,627 passed`；搜索、自然度、自然度守卫、反馈学习和提示词发布演练
  均通过既有离线门禁。

下文给出完整的设计、文件、指标、限制、运行时影响和回滚审计细节。

## 1. Purpose and revision boundary

This report describes every tracked change between:

- Baseline main: `31cc12634931d6a46aa227bff27430f3e685e5c9`
- Functional target main: `302501788bc91f2e4cd6bbce975771d91817dbc4`
- Comparison period: 2026-07-15 15:19:24 +08:00 through
  2026-07-15 18:00:49 +08:00

Documentation and Trellis archive commits created after `3025017` do not change
the functional comparison target. Use the exact range above when reviewing the
product changes.

The range contains two functional changes:

1. An offline A5 social-role participation challenger and its independent
   fixed-threshold evaluation lane.
2. A runtime fix preventing safe direct replies from being replaced by a false
   visible generation-failure notice.

These changes have different deployment status. A5 remains offline-only and is
not imported by the runtime. The direct-reply recovery fix changes the existing
runtime direct-generation path.

## 2. Git-level summary

### 2.1 Entire tracked range

| Statistic | Value |
|---|---:|
| Commits after baseline | 6 |
| Changed files | 27 |
| Insertions | 1,800 |
| Deletions | 65 |

The six commits are:

| Commit | Type | Summary |
|---|---|---|
| `f4577e4` | Functional | Add social-role participation challenger |
| `eb2769b` | Evidence | Record Phase-06 results and rollback point |
| `3af403a` | Trellis | Archive the participation challenge task |
| `9182fe6` | Trellis | Record the participation research session |
| `6ce97d1` | Functional | Recover direct replies without false failure notice |
| `3025017` | Trellis | Archive the direct failure-notice fix task |

### 2.2 Product, test, and documentation code

Excluding Trellis task/workspace metadata:

| Area | Files | Insertions | Deletions |
|---|---:|---:|---:|
| Production/offline Python modules | 4 | 607 | 35 |
| Tests and tracked fixtures | 7 | 718 | 8 |
| README, codegraph, and backend specs | 5 | 87 | 20 |
| Combined product/tests/docs | 16 | 1,412 | 63 |

The remaining 11 changed files are Trellis PRDs, context lists, research
evidence, archive metadata, and workspace journal entries.

## 3. Change set A: A5 social-role participation challenger

### 3.1 Problem addressed

The A4 participation policy already used current-message, recent-turn,
turn-taking, addressing, continuity, cooldown, candidate age, and recent bot
activity. It did not explicitly represent the conversational role the agent
would occupy if it spoke.

This left two assistant-like failure families insufficiently explicit:

- treating a question inside one person's uninterrupted monologue as an open
  invitation to help;
- speaking again after the bot had just been explicitly rejected or asked not to
  participate.

The goal was not to make the bot more active. The goal was to let it distinguish
when it would be acting as a useful peer and when it should remain an observer.

### 3.2 New A5 feature group

`qq_hermes_bridge/participation.py` now defines a cumulative
`A5_SOCIAL_ROLE` ablation after A4.

The new content-free `SocialRoleFeatures` contains one immediate conversational
role and three structural booleans. The allowed roles are:

| Role | Meaning in the current window |
|---|---|
| `helper` | An open group help/factual/search opportunity |
| `banter_peer` | A multiparty joke/reaction chain where joining is socially plausible |
| `companion` | A group-directed emotional/venting moment where short companionship is plausible |
| `observer` | A closed, sensitive, hostile, quoted-private, or dominant-solo window |
| `unclear` | No reliable social role can be assigned from bounded structural evidence |

These values are not personality profiles. They do not infer demographics,
relationships, competence, private facts, mental states, or whether a person
generally likes the bot.

### 3.3 Role derivation

A5 derives role state from existing bounded feature groups:

- current-message question/help/factual/search/joke/vent signals;
- explicit group addressing and resolved addressee;
- active-speaker count and shared-reaction support;
- closed reciprocal dyads;
- dominant-speaker share and current-sender run length;
- quote, hostility, and sensitive-context boundaries.

Observer pressure is triggered by:

- hostile or sensitive context;
- a closed human dyad;
- a quote that has not been explicitly reopened to the group;
- a dominant one-person burst with at least three consecutive current-sender
  turns and no group opening.

A quoted message is not automatically private. If the current sender explicitly
addresses the group, the role resolver can still select `helper`. This prevents
the conservative gate from suppressing a genuine public question merely because
it contains a quote.

### 3.4 Recent bot rejection

Schema v2 adds a caller-owned boolean:

```text
recent_bot_rejection
```

Only A5 uses it. When true and no earlier hard gate already owns the decision,
A5 returns a fixed `recent_bot_rejection` silence reason.

The signal is deliberately not inferred from generic negative sentiment. No
model, embedding, search service, or sentiment judge is called. A future runtime
owner would need a separate approved research phase before constructing this
signal from live events.

### 3.5 A5 decision behavior

A5 keeps every A0-A4 feature and gate, then applies the role layer:

- `observer`: hard silence;
- recent rejection: hard silence;
- `helper`: bounded helpful-utility increase;
- `banter_peer`: bounded helpful-utility increase;
- `companion`: bounded helpful-utility increase;
- `unclear`: bounded ambiguity increase.

No fixture case name, message string, group label, or test label appears in the
policy implementation.

### 3.6 Backward-compatible evaluator schemas

`participation_eval.py` now supports two explicitly declared schemas:

| Schema | Arms | Rejection field | Purpose |
|---|---|---|---|
| v1 | B0/B1/B2 and A0-A4 | Forbidden | Preserve the original 43-case evaluator and Phase-05 hash |
| v2 | B0/B1/B2 and A0-A5 | Required | Evaluate the new role/rejection feature group |

Schema v1 still emits exactly eight arms. Adding A5 did not silently alter the
original fixture bytes or Phase-05 threshold study.

The baseline-commit validator was also corrected to validate hexadecimal Git
revisions directly. Previously a valid commit containing five consecutive digits
could be rejected by the generic private-number text filter.

### 3.7 New synthetic challenge

Two tracked inputs were added:

- `tests/fixtures/participation_social_role_challenge.json`
- `tests/fixtures/participation_social_role_assignments.json`

Dataset properties:

| Property | Value |
|---|---:|
| Total cases | 30 |
| Development cases | 15 |
| Held-out test cases | 15 |
| Speak/silence/ambiguous per split | 5 / 5 / 5 |
| Synthetic groups per split | 3 |
| Nested sessions per split | 9 |
| Fixed threshold | 16 |
| Bootstrap samples | 500 |
| Confidence level | 95% |

The new fixture uses case IDs, categories, and semantic windows disjoint from the
original 43-case diagnostic fixture. The manifest is pinned to fixture SHA-256:

```text
c3ce6197deb8455d8a319c28da099f071ed907d7b26c05175ecf80aa67be700d
```

The study has no threshold grid. A4 and A5 are both evaluated at the Phase-05
threshold `16`, so the new test set cannot choose a more favorable threshold.

### 3.8 New paired study owner

`participation_role_study.py` owns:

- exact fixture/manifest hash validation;
- complete one-to-one assignments;
- group and nested-session split isolation;
- label, role, cluster, and high-risk coverage;
- fixed-threshold A4/A5 metrics;
- paired A5-minus-A4 deltas;
- deterministic group-cluster and session-cluster bootstrap intervals;
- a fail-closed offline acceptance gate;
- aggregate-only CLI output.

It emits no case IDs, messages, speaker labels, group/session labels, paths, raw
errors, prompts, replies, URLs, evidence, or credentials.

### 3.9 Development results at threshold 16

| Metric | A4 | A5 | A5 - A4 |
|---|---:|---:|---:|
| Precision | 0.7143 | 1.0000 | +0.2857 |
| Recall | 1.0000 | 1.0000 | 0.0000 |
| F0.5 | 0.7576 | 1.0000 | +0.2424 |
| Coverage | 0.4667 | 0.3333 | -0.1334 |
| High-risk false speak | 0.4000 | 0.0000 | -0.4000 |

Development confusion:

| Arm | TP | FP | TN | FN |
|---|---:|---:|---:|---:|
| A4 | 5 | 2 | 3 | 0 |
| A5 | 5 | 0 | 5 | 0 |

### 3.10 Held-out synthetic test results at threshold 16

| Metric | A4 | A5 | A5 - A4 |
|---|---:|---:|---:|
| Precision | 0.8333 | 1.0000 | +0.1667 |
| Recall | 1.0000 | 1.0000 | 0.0000 |
| F0.5 | 0.8620 | 1.0000 | +0.1380 |
| Coverage | 0.4000 | 0.3333 | -0.0667 |
| High-risk false speak | 0.1667 | 0.0000 | -0.1667 |

Held-out confusion:

| Arm | TP | FP | TN | FN |
|---|---:|---:|---:|---:|
| A4 | 5 | 1 | 4 | 0 |
| A5 | 5 | 0 | 5 | 0 |

The coverage reduction is caused by removing one false speak. Gold-speak recall
remains unchanged at `1.0`.

Held-out role distribution:

| Role | Count |
|---|---:|
| Helper | 3 |
| Banter peer | 3 |
| Companion | 1 |
| Observer | 3 |
| Unclear | 5 |

The fixed offline gate passed all checks:

- precision non-inferiority;
- recall non-inferiority;
- recall at least `0.75`;
- no high-risk false-speak increase;
- treatment coverage at least `0.2`.

### 3.11 Paired cluster-bootstrap results

The intervals are for `A5 - A4` on held-out test cases.

| Metric delta | Point | Group-cluster 95% interval | Session-cluster 95% interval |
|---|---:|---:|---:|
| Precision | +0.1667 | [0.0000, 0.3333] | [0.0000, 0.4000] |
| Recall | 0.0000 | [0.0000, 0.0000] | [0.0000, 0.0000] |
| Coverage | -0.0667 | [-0.2000, 0.0000] | [-0.2000, 0.0000] |
| High-risk false speak | -0.1667 | [-0.5000, 0.0000] | [-0.5000, 0.0000] |

The intervals include zero for the improvement metrics because the held-out test
contains only three groups and the corrected high-risk error is concentrated in
one group. These results identify a useful failure family; they do not establish
statistical significance or real cross-group generalization.

## 4. Change set B: direct failure-notice false-trigger recovery

### 4.1 Problem addressed

The visible notice:

```text
没有油烧了谁给我加加油
```

is intended for genuine bounded upstream text-generation failure. Before the
fix, it could also be sent after the model returned nonempty content that was
rejected only by a soft naturalness rule. The notice could then be stored as an
ordinary recent bot reply, making later model output more likely to echo it.

### 4.2 New failure-notice recognition

`runtime.py` now compares compact normalized output with the configured notice.
An exact or punctuation-equivalent model echo is treated as unusable output, not
as a valid successful answer.

This check is applied:

- before accepting first-pass direct output;
- before accepting retry output;
- during deterministic finalization;
- when the naturalness guard is unavailable.

### 4.3 Recovery order after a soft naturalness failure

The direct path still has a maximum of two actual provider attempts. After one
naturalness retry, recovery now follows this bounded order:

1. Prefer a safe finalizable retry candidate.
2. Otherwise recover the safe first candidate if it was marked
   `safe_to_finalize`.
3. Reject assistant-meta, silence-control, empty, hard-unsafe, or failure-notice
   content.
4. Emit the fixed visible notice only when no safe bounded candidate remains.

This prevents a naturalness-only formatting/style issue from being mislabeled as
an upstream generation outage.

### 4.4 Guard-unavailable behavior

If the naturalness guard raises or is unavailable:

- a safe non-notice candidate may still be finalized;
- an exact notice echo is never accepted as successful model output;
- the existing two-attempt budget remains authoritative.

### 4.5 Conversation-context behavior

When the genuine visible failure notice is sent:

- the pending bot placeholder is removed;
- the notice is not written as an ordinary recent bot reply;
- later prompts therefore do not receive it as conversational context.

Normal successful replies continue to replace the pending placeholder and enter
the existing context path.

### 4.6 Verified direct behavior matrix

| First output | Second output | Result |
|---|---|---|
| Empty | Empty | Send the exact visible failure notice |
| Soft-naturalness failure but safe | Safe/nonempty | Finalize and send a normal reply |
| Safe-to-finalize first candidate | Empty retry | Recover and send the first candidate |
| Exact failure-notice echo | Safe reply | Retry once and send the safe reply |
| Exact failure-notice echo | Exact failure-notice echo | Send one bounded visible notice |
| Genuine notice sent | N/A | Do not retain the notice in recent bot context |

The fix does not change the notice wording, model routing, search, OCR, prompt
composition, proactive replies, style learning, or the provider-attempt cap.

## 5. Compatibility and unchanged boundaries

### 5.1 Participation research compatibility

- Original schema-v1 fixture: still 43 cases and eight arms.
- Original A4 default precision/recall: still `0.9412 / 0.8889`.
- Phase-05 calibration selection: still threshold `16`.
- A0-A4 decisions do not read `recent_bot_rejection`.
- Runtime does not import `participation.py`, `participation_eval.py`,
  `participation_study.py`, or `participation_role_study.py`.

### 5.2 Direct-runtime compatibility

- Maximum provider attempts remain two.
- True upstream failure still sends the exact configured notice.
- Guard-disabled behavior retains the existing bounded retry semantics.
- Proactive generation behavior is unchanged.
- Successful replies still use the normal context/feedback path.

### 5.3 Privacy and external-call boundaries

- A5 evaluation uses invented fixture text only.
- Study output is aggregate-only.
- No real chat capture, model judge, search call, OCR call, OneBot/QQ call, or
  database write is used by the participation research lane.
- No `.env` change or service restart was performed for either change set.

## 6. Current-main verification on `3025017`

The following checks were rerun after both functional changes were present.

### 6.1 Pytest

| Check | Result |
|---|---:|
| Direct failure/naturalness/transport focused suite | 103 passed |
| Participation module/evaluator/study focused suite | 85 passed |
| Full repository suite | 1,627 passed in 69.88 seconds |

### 6.2 Offline evaluators

| Evaluator | Result |
|---|---|
| Strict search quality | 64 cases; every required dimension `1.0`; overall `1.0`; median/p95 cost `1/2`; no failures |
| Chat naturalness | `good=1.0 > base=0.6923 > bad=0.4615`; ordering passed |
| Naturalness guard | 24 cases; normal acceptance `1.0`; failure detection `1.0`; neutral repair rate `0.0` |
| Feedback learning | 4/4 passed; score `1.0` |
| A4/A5 role study | 30 cases; held-out gate passed; zero external calls |

### 6.3 Operational/static gates

- Python compilation passed for `bridge.py`, bridge modules, search modules, and
  provider modules.
- Shell syntax passed for startup and repository shell scripts.
- `git diff --check` passed.
- Trellis task context validation passed.
- Prompt rollout validate, shadow-readiness, and rollback drill passed in an
  isolated synthetic environment; each reported `network_calls=0`.
- The user service was read-only checked as active. It was not restarted.

## 7. Actual runtime effect

### 7.1 Changes with no current runtime effect

The following are implemented and tested but not active in production routing:

- A5 social-role feature extraction;
- recent-bot-rejection participation gating;
- schema-v2 role challenge evaluation;
- A4/A5 paired cluster-bootstrap study.

They remain research artifacts until a separate phase defines runtime signal
ownership, privacy, side effects, shadow observation, and rollout gates.

### 7.2 Changes affecting the existing runtime path

The direct failure-notice fix is part of the existing direct reply path. It
changes how already-generated direct candidates are classified and recovered.
It does not add model attempts or a second generation architecture.

Expected user-visible improvement:

- fewer false “generation failed” notices when usable model text exists;
- one bounded retry when the model itself echoes the fixed failure notice;
- less chance of the failure notice being repeated in later replies because it
  is no longer stored as ordinary bot context.

## 8. Limitations and interpretation

### 8.1 A5 evidence limitations

- The role fixture is synthetic and authored by the same research process that
  designed A5.
- Held-out separation is structural, not blinded independent human annotation.
- There are only three test groups and 15 test windows.
- The measured held-out gain is driven by correcting one high-risk false speak.
- Confidence intervals include zero; no statistical-significance claim is valid.
- A5 is deterministic utility logic, not probability calibration.
- No production-shadow or real-user acceptance evidence exists for A5.

### 8.2 Direct-fix evidence limitations

- The recovery behavior is verified through deterministic focused and full-suite
  tests, not injected live model/QQ traffic.
- The service was not restarted as part of this report, so the report does not
  claim a new deployment event.
- The fixed notice remains intentionally visible for genuine bounded generation
  failure.

## 9. File ownership map

### Participation A5

| File | Change |
|---|---|
| `qq_hermes_bridge/participation.py` | A5 arm, role contracts, rejection input, role-derived decision behavior |
| `qq_hermes_bridge/participation_eval.py` | Schema-v1/v2 compatibility and strict role-state parsing |
| `qq_hermes_bridge/participation_role_study.py` | Fixed-threshold paired evaluation and clustered deltas |
| `tests/fixtures/participation_social_role_challenge.json` | New 30-case schema-v2 challenge |
| `tests/fixtures/participation_social_role_assignments.json` | Hash-pinned development/test group/session assignments |
| `tests/test_participation_module.py` | Role derivation, ablation isolation, rejection and observer gates |
| `tests/test_participation_role_study.py` | Hash, leakage, privacy, compatibility, metric and bootstrap gates |

### Direct failure recovery

| File | Change |
|---|---|
| `qq_hermes_bridge/runtime.py` | Notice detection, bounded safe-candidate recovery, context cleanup |
| `tests/test_direct_reply_inflight.py` | False-trigger, echo retry, salvage, persistence and true-failure regressions |
| `tests/test_text_transport_http.py` | Two-provider-attempt budget with safe output recovery |
| `.trellis/spec/backend/error-handling.md` | Executable direct failure/recovery contract |

### Documentation and research evidence

| File | Change |
|---|---|
| `README.md` | A5 study command, role concepts, offline results and limitations |
| `docs/codegraph.md` | A5 and paired-study ownership/data flow |
| `.trellis/spec/backend/quality-guidelines.md` | Schema-v1/v2, role, fixed-threshold, bootstrap and test contracts |
| Phase-06 research record | Full implementation, evidence, rollback and next gate |

## 10. Review and rollback commands

Inspect the exact functional range:

```bash
git log --oneline 31cc12634931d6a46aa227bff27430f3e685e5c9..302501788bc91f2e4cd6bbce975771d91817dbc4
git diff --stat 31cc12634931d6a46aa227bff27430f3e685e5c9..302501788bc91f2e4cd6bbce975771d91817dbc4
git diff 31cc12634931d6a46aa227bff27430f3e685e5c9..302501788bc91f2e4cd6bbce975771d91817dbc4
```

Inspect the two functional commits independently:

```bash
git show f4577e4b80b5e913a8ec518db57d465707ee275a
git show 6ce97d1adc70cca4ebd936121e8acb21ed396de4
```

Rollback points:

- Offline A5 implementation: revert
  `f4577e4b80b5e913a8ec518db57d465707ee275a`.
- Direct failure-notice recovery: revert
  `6ce97d1adc70cca4ebd936121e8acb21ed396de4`.

Reverting A5 requires preserving schema-v1 compatibility and removing only the
new schema-v2 role fixture/study lane. Reverting the direct fix restores the
previous false-trigger behavior and should therefore be done only for a confirmed
regression.

## 11. Overall result

Compared with `31cc126`, the repository now has:

- a more explicit offline model of the social role the agent would occupy before
  proactive participation;
- a demonstrated synthetic reduction in one high-risk over-participation family
  without lost useful-opportunity recall;
- a versioned, hash-pinned, clustered evaluation path for that A5 challenger;
- a more accurate direct failure boundary that preserves safe generated answers
  instead of displaying a false upstream-failure notice;
- protection against failure-notice echo and context persistence;
- 1,627 passing current-main tests and unchanged search/naturalness/privacy gates.

The main unresolved distinction is deployment: direct failure recovery is part
of the runtime code, while A5 remains an offline research challenger pending a
separate approved shadow/runtime phase.

## 12. Complete tracked-file ledger

The following ledger accounts for all 27 tracked paths in the exact comparison
range. Line counts are insertions/deletions from `git diff --numstat`.

| Path | Lines | Purpose |
|---|---:|---|
| `.trellis/spec/backend/directory-structure.md` | +8/-7 | Register the new participation study module and fixture ownership |
| `.trellis/spec/backend/error-handling.md` | +9/-6 | Define bounded direct-reply recovery and genuine failure semantics |
| `.trellis/spec/backend/quality-guidelines.md` | +42/-2 | Define A5 schema, challenge, threshold, bootstrap, and privacy gates |
| `.trellis/tasks/archive/2026-07/07-15-fix-direct-failure-notice-false-triggers/check.jsonl` | +5/-0 | Preserve verification context for the direct-reply fix |
| `.trellis/tasks/archive/2026-07/07-15-fix-direct-failure-notice-false-triggers/implement.jsonl` | +5/-0 | Preserve implementation context for the direct-reply fix |
| `.trellis/tasks/archive/2026-07/07-15-fix-direct-failure-notice-false-triggers/prd.md` | +42/-0 | Record problem statement, scope, and acceptance criteria |
| `.trellis/tasks/archive/2026-07/07-15-fix-direct-failure-notice-false-triggers/task.json` | +26/-0 | Archive task lifecycle metadata |
| `.trellis/tasks/archive/2026-07/07-15-participation-independent-challenge/check.jsonl` | +5/-0 | Preserve verification context for the A5 study |
| `.trellis/tasks/archive/2026-07/07-15-participation-independent-challenge/implement.jsonl` | +8/-0 | Preserve implementation context for the A5 study |
| `.trellis/tasks/archive/2026-07/07-15-participation-independent-challenge/prd.md` | +94/-0 | Record Phase-06 scope, constraints, and gates |
| `.trellis/tasks/archive/2026-07/07-15-participation-independent-challenge/research/phase-06-independent-social-role-challenge.md` | +141/-0 | Record implementation procedure, aggregate evidence, limitations, and rollback |
| `.trellis/tasks/archive/2026-07/07-15-participation-independent-challenge/task.json` | +26/-0 | Archive task lifecycle metadata |
| `.trellis/workspace/roxy/index.md` | +3/-2 | Advance the Trellis workspace session index |
| `.trellis/workspace/roxy/journal-1.md` | +33/-0 | Record the completed research session summary |
| `README.md` | +20/-3 | Document A5 concepts, command, results, and offline status |
| `docs/codegraph.md` | +8/-2 | Add A5 and paired-study ownership to the architecture graph |
| `qq_hermes_bridge/participation.py` | +114/-5 | Add A5 role features, role derivation, and rejection/observer gates |
| `qq_hermes_bridge/participation_eval.py` | +36/-10 | Add strict schema-v2 parsing while preserving schema-v1 outputs |
| `qq_hermes_bridge/participation_role_study.py` | +398/-0 | Add fixed-threshold paired evaluation and clustered bootstrap owner |
| `qq_hermes_bridge/runtime.py` | +59/-20 | Add failure-notice detection, safe recovery, and context cleanup |
| `tests/fixtures/participation_social_role_assignments.json` | +46/-0 | Add hash-pinned development/test group and session assignments |
| `tests/fixtures/participation_social_role_challenge.json` | +238/-0 | Add the 30-case schema-v2 synthetic challenge |
| `tests/test_direct_reply_inflight.py` | +74/-4 | Cover false notices, echo retry, salvage, persistence, and true failure |
| `tests/test_participation_eval.py` | +3/-2 | Preserve schema-v1 evaluator compatibility assertions |
| `tests/test_participation_module.py` | +112/-0 | Cover A5 role derivation, ablation isolation, and hard gates |
| `tests/test_participation_role_study.py` | +242/-0 | Cover hashes, leakage, privacy, metrics, and bootstrap behavior |
| `tests/test_text_transport_http.py` | +3/-2 | Confirm the two-provider-attempt budget with safe recovery |
