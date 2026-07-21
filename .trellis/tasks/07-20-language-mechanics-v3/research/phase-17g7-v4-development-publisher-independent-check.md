# Phase-17G7 V4 development publisher 提交后独立检查

## 检查目标、假设与结论

本阶段对修正后的 V4 development publisher 做提交后独立验收。假设是：若完整 result replay、逐事件精确计数、
目录/回执 inode capability、保留结果可见性与 terminal 边界都已闭合，则重签名伪造、名称替换竞态和终态后
清理异常均不能改变唯一事务结论。

结论：修正提交通过限定独立检查，Phase-17G6 implementation commit 被正式取代；publisher source freeze 和
固定执行仍未授权。本结论只适用于下列确切 commit/tree，不外推到未来修改。

## 基线、变量、feature groups 与实验条件

```text
superseded G6 commit = a7090e23c9ade871d740823e0b641a41084c2b65
corrected implementation commit = fea0535c9a4c0e54cc9c1586ff449df4e5f3831b
corrected commit parent = a7090e23c9ade871d740823e0b641a41084c2b65
publisher source Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
focused-test Git blob = 69bd3ed489862751685523592eaeffcfb5c9aa42
G7A record first Git blob = c0a9f0bbaf313e0032199249d5f8c1ace68941cb
G7B record first Git blob = 4cd0ac5370f59a0bbb00ebde1aa3a1803a120cde
publisher placeholders = four zeros
FIXED_DEVELOPMENT_AUTHORIZED = false
```

检查按四个 feature groups 组织：

1. semantic replay：真实输入参数传入冻结 evaluator result validator；
2. evidence conservation：success prefix、failure terminal、输入与输出逐操作计数；
3. filesystem capability：directory、receipt writer/readback、failure reopen 的 device/inode 绑定；
4. lifecycle boundary：result terminal append、retained result visibility、post-terminal close。

所有条件只使用虚构 canonical bytes、pytest 临时目录和私有 fault seams。没有读取固定输入、调用固定 public
publisher、导入已耗用 fixture publisher 或访问 future/artifact regression。

## 独立源码审查结果

### Public/governance 不变量

- `__all__`、公开 signatures、outcome 三状态、14-key protocol map 与 7-key evaluator map 未改变。
- 四个 implementation placeholders 仍全零，authorization 仍为 exact false；public fixed entry 在构造固定路径前
  继续以 source boundary fail closed。
- receipt/failure root key sets、事件顺序、签名域、source 双标签和 actual artifact binding 未扩展。

### Result replay 与计数

- publisher 在 `evaluation_completed` 前调用 exact `study.validate_result_bytes`，参数为 observed result、真实
  manifest/development bytes、固定 development binding 与冻结 evaluator source。
- evaluation/result-intent prefix 必须等于 exact evaluation counts，不能把 terminal 的 result create 提前复制。
- failure terminal validator 同时绑定 prefix 长度、failure stage、target state 与允许的实际操作进度；即使
  failure bytes 和 receipt 一起重签名，也不能声称未执行的 result operation。
- 输入与 target 计数只在相应操作完成后递增；failed open、failed read、failed decode、failed write/fsync/
  readback/validation 不再被预报。

### 文件系统事务与终态

- directory path 的 `lstat` identity 与 opened directory fd identity 必须一致，path swap 不能重定向事务。
- 每次 receipt append 的 writer/readback 都要求 regular、single-link、0644 和相同 device/inode。
- failure terminal append 重新打开 receipt 时绑定 initial receipt identity；同内容替换文件也只能形成 incomplete
  outcome，不能得到伪 terminal。
- `result_receipt_append` fault seam 能稳定复现“result target 已验证、terminal receipt 未确认”的边界；只有
  actual validated result 可在 preservation 失败时保留。
- durable terminal 之后的 close 错误被限制为资源清理，不会创建第二种 terminal 或反转 success/failure。

## 测试、命令与结果

提交后只运行下列限定检查：

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_development_publication.py
34 passed in 0.38s

named py_compile = pass, publisher source + focused test
named AST/import/capability scan = pass, 2 / 2 files
Trellis implement context validation = 123 / 123
Trellis check context validation = 123 / 123
```

敌对回归覆盖 exact API、governance、CLI inertness、terminal actual bytes、prefix mutation、完整 result replay、
success/failure operation conservation、input stage、second-call zero evaluation、symlink/hardlink/mode、短写/EINTR/
zero write、directory/receipt inode replacement、retained artifacts、result terminal append 和 post-terminal close。

未运行 broad pytest、fixed publisher、fixture publisher、artifact regression、固定/未来 reader。

## 隐私、安全、可观测性与回滚

```text
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition locator/path/stat/open/read/hash/decode/evaluate/import = 0
spent fixture publisher imports/opens/calls = 0 / 0 / 0
historical artifact reader imports/calls = 0 / 0
real chat/private input reads = 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
```

测试与文档不含聊天、私有标识、提示词、搜索证据、URL、秘密或运行时原始内容。可观测输出仍限于固定状态、
固定错误码、aggregate counts 与 commit/blob identities。

可靠回滚点是 corrected implementation commit `fea0535c9a4c0e54cc9c1586ff449df4e5f3831b`。
返回旧 G6 commit 会重新引入 G7A 缺陷，因此只能作为历史复现点，不能作为可接受 rollback target。

## 已知限制与下一门槛

本检查不证明 repository/index preflight，不生成官方 receipt/result/failure，不冻结 publisher source，不授权固定
development execution。测试中的 full evaluator validator 使用精确参数的虚构 stub；它证明调用与拒绝边界，
不替代未来固定输入上的 committed preflight。

下一阶段只能是单独的 publisher implementation documentation anchor，然后才可按既有协议执行 constants-only
四值 source freeze；authorization 必须继续为 false。任何 source/test 改动都会使本 G7 acceptance 失效并要求
新的独立记录。

```text
post-commit independent publisher check = passed
publisher implementation acceptance = true for fea0535c9a4c0e54cc9c1586ff449df4e5f3831b only
publisher source freeze = unauthorized
fixed development execution = unauthorized
final independent-check record commit = pending
```
