# Search Skill Reply Latency Coordination Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a prompt-layer single-turn search contract so qq-hermes uses `any-search-skill` when needed, avoids unnecessary search latency for ordinary chat, and never sends unusable interim “searching, wait” replies.

**Architecture:** Implement this as a small prompt-service change backed by focused prompt-render tests. Keep the search policy in a shared constant near existing prompt policy constants, then reference it from direct and proactive high-priority runtime strategy sections so both rich and fast prompt profiles receive the same contract.

**Tech Stack:** Python 3, existing qq-hermes prompt rendering in `qq_hermes_bridge/prompt_service.py`, pytest tests in `tests/test_prompt_service_module.py`, Hermes skill name string `any-search-skill`.

## Global Constraints

- MVP is prompt/test only; do not implement runtime-managed search or delayed follow-up delivery.
- Do not log full prompts, chat text, URLs, search result bodies, model output bodies, tokens, credentials, API env names, or provider responses.
- Preserve direct output contract: `只输出要发到群里的正文。`
- Preserve proactive output contract and keep rendered proactive prompts containing `<SILENT>` exactly once.
- Direct rendered prompts must not contain `<SILENT>`.
- Keep existing external metric evidence gates for concrete numbers/rankings/scale/revenue/growth intact.
- Do not modify `/home/roxy/.hermes/config.yaml`.
- Do not commit unless explicitly requested.

---

## File Structure

- Modify: `qq_hermes_bridge/prompt_service.py`
  - Add a shared search single-turn contract constant.
  - Include the contract in direct `response_strategy` wording.
  - Include the contract in proactive `decision_strategy` wording while preserving silence-first behavior.
- Modify: `tests/test_prompt_service_module.py`
  - Add direct prompt assertions for fast/no-search cases, required-search cases, and forbidden interim search promises.
  - Add proactive prompt assertions for single-turn search behavior and `<SILENT>` count preservation.

---

### Task 1: Add tests for the direct single-turn search contract

**Files:**
- Modify: `tests/test_prompt_service_module.py`

**Interfaces:**
- Consumes: existing `prompt_service.build_rendered_chat_prompt(**DIRECT_PROMPT_KWARGS)` helper pattern in the test file.
- Produces: failing tests that define direct prompt requirements before implementation.

- [ ] **Step 1: Add a direct prompt test**

Add this test near the existing direct prompt-render tests in `tests/test_prompt_service_module.py`:

```python
def test_direct_prompt_includes_single_turn_search_contract():
    rendered = prompt_service.build_rendered_chat_prompt(**DIRECT_PROMPT_KWARGS)

    assert "any-search-skill" in rendered.text
    assert "本地上下文" in rendered.text
    assert "主观聊天" in rendered.text
    assert "不要为了搜索而搜索" in rendered.text
    assert "实时、外部、易变或不确定事实" in rendered.text
    assert "同一次生成" in rendered.text
    assert "查找中" in rendered.text
    assert "等下告诉你" in rendered.text
    assert "不要先发" in rendered.text
    assert "<SILENT>" not in rendered.text
```

- [ ] **Step 2: Run the new test to verify it fails**

Run:

```bash
./venv/bin/python -m pytest tests/test_prompt_service_module.py::test_direct_prompt_includes_single_turn_search_contract -q
```

Expected before implementation: FAIL because the current direct prompt does not yet contain all of the single-turn/no-interim wording.

---

### Task 2: Implement the shared search contract and direct prompt wording

**Files:**
- Modify: `qq_hermes_bridge/prompt_service.py`

**Interfaces:**
- Consumes: `SEARCH_SKILL_NAME` constant.
- Produces: `SEARCH_SINGLE_TURN_CONTRACT_RULES: tuple[str, ...]`, direct prompt text containing the contract.

- [ ] **Step 1: Add a shared constant**

In `qq_hermes_bridge/prompt_service.py`, immediately after `SEARCH_SKILL_NAME = "any-search-skill"`, add:

```python
SEARCH_SINGLE_TURN_CONTRACT_RULES = (
    f"需要实时、外部、易变或不确定事实才能给出可靠答案时，主动调用 {SEARCH_SKILL_NAME}；不需要用户明确说“搜/查”。",
    "本地上下文、主观聊天、接梗、稳定常识、用户已给出的材料足够时，不要为了搜索而搜索，优先快速自然回复。",
    "如果决定搜索，必须在同一次生成里等搜索完成后再给最终回复；不要先发“查找中/等下告诉你/我去搜一下再说”等中间态承诺。",
    "工具不可用、超时、失败或证据不足时，不要假装查过；只能给一条最终降级回复：说明无法核查、带不确定性回答或简短追问。",
)
```

- [ ] **Step 2: Update direct `response_strategy` text**

In `build_direct_prompt_request()`, locate the `PromptSection` with `key="response_strategy"`. Replace the existing search-related direct wording inside its `body=(...)` with this block while keeping the surrounding style and metric evidence wording:

```python
f"本次风格：{style_hint}\n"
"先判断当前消息是在提问、吐槽、接梗还是回复上一条；只回答这一次需要接的话。\n"
+ "\n".join(SEARCH_SINGLE_TURN_CONTRACT_RULES)
+ "\n"
"外部具体数值/排名/规模/金额/流水/收入/增长率等指标估算，先核实实体、用户指定场景/范围和同目标指标依据；证据不足不给数字，除非明确假设粗估。\n"
"搜索成功后基于结果简短回答；工具不可用、失败或结果不足时，不要假装查过，简短说明无法核查或带不确定性回答。\n"
"如果信息不足可以简短追问；如果只是普通群聊接梗、主观聊天或本地上下文已足够，优先自然短句，不要写成分析报告。"
```

Be careful with Python string concatenation: keep the `body=(...)` expression valid. If the surrounding code uses adjacent string literals, the `+ "\n".join(...) + "\n"` part must be explicitly concatenated as shown.

- [ ] **Step 3: Run the direct prompt test**

Run:

```bash
./venv/bin/python -m pytest tests/test_prompt_service_module.py::test_direct_prompt_includes_single_turn_search_contract -q
```

Expected after implementation: PASS.

---

### Task 3: Add proactive prompt contract tests

**Files:**
- Modify: `tests/test_prompt_service_module.py`

**Interfaces:**
- Consumes: existing `prompt_service.build_rendered_proactive_prompt(**PROACTIVE_PROMPT_KWARGS)` helper pattern in the test file.
- Produces: failing tests that define proactive prompt requirements before implementation.

- [ ] **Step 1: Add a proactive prompt test**

Add this test near the existing proactive prompt-render tests:

```python
def test_proactive_prompt_includes_single_turn_search_contract_once_silent():
    rendered = prompt_service.build_rendered_proactive_prompt(**PROACTIVE_PROMPT_KWARGS)

    assert "any-search-skill" in rendered.text
    assert "不要为了搜索而搜索" in rendered.text
    assert "同一次生成" in rendered.text
    assert "查找中" in rendered.text
    assert "等下告诉你" in rendered.text
    assert "不要先发" in rendered.text
    assert "不要让搜索能力提高插话积极性" in rendered.text
    assert rendered.text.count("<SILENT>") == 1
```

- [ ] **Step 2: Run the proactive prompt test to verify it fails**

Run:

```bash
./venv/bin/python -m pytest tests/test_prompt_service_module.py::test_proactive_prompt_includes_single_turn_search_contract_once_silent -q
```

Expected before proactive implementation: FAIL because the current proactive prompt does not yet contain all of the shared single-turn/no-interim wording.

---

### Task 4: Apply the shared contract to proactive prompt wording

**Files:**
- Modify: `qq_hermes_bridge/prompt_service.py`

**Interfaces:**
- Consumes: `SEARCH_SINGLE_TURN_CONTRACT_RULES` from Task 2.
- Produces: proactive prompt text containing the contract while preserving `<SILENT>` exactly once.

- [ ] **Step 1: Update proactive `decision_strategy` text**

In `build_proactive_prompt_request()`, locate the `PromptSection` with `key="decision_strategy"`. Replace the existing proactive search-related wording with this body structure:

```python
f"触发信号：{trigger_reasons}\n"
"触发信号只代表候选热度，不代表必须发言；先主动判断话题插入性和最近两三条高权重群友消息是否还留有自然接话点。\n"
"即使已经进入主动回复生成，如果没有自然插入点、没有值得补的一句，仍按输出要求保持沉默。\n"
"若已经决定有自然接话点，再按以下联网核查规则判断是否需要搜索；不要让搜索能力提高插话积极性。\n"
+ "\n".join(SEARCH_SINGLE_TURN_CONTRACT_RULES)
+ "\n"
"若准备接外部具体数值/排名/规模/金额/流水/收入/增长率等指标估算，先核实实体、用户指定场景/范围和指标依据；弱证据或相邻场景不足时不要硬估，优先沉默或只自然说明不能可靠估。\n"
"搜索成功后基于结果简短接一句；工具不可用、失败或结果不足时，不要假装查过或凭印象编造。只有这句不确定/无法核查本身也是自然接话时才可简短说明，否则保持沉默。\n"
"只有有自然接话点时才输出一句群友式短句；如果只能解释规则、复读旧话题/旧梗，或无法自然说明不确定，就按输出要求保持沉默。"
```

Do not add `<SILENT>` anywhere in this section. The only `<SILENT>` occurrence should remain in the proactive output contract.

- [ ] **Step 2: Run the proactive prompt test**

Run:

```bash
./venv/bin/python -m pytest tests/test_prompt_service_module.py::test_proactive_prompt_includes_single_turn_search_contract_once_silent -q
```

Expected after implementation: PASS.

---

### Task 5: Verify existing prompt contracts and evidence gates

**Files:**
- Modify: `tests/test_prompt_service_module.py` only if existing tests need minor assertion updates.

**Interfaces:**
- Consumes: direct/proactive rendered prompt helpers.
- Produces: regression confidence that search coordination did not weaken existing constraints.

- [ ] **Step 1: Add or strengthen an evidence-gate regression test**

If not already covered clearly, add this test:

```python
def test_search_contract_preserves_external_metric_evidence_gate():
    direct = prompt_service.build_rendered_chat_prompt(**DIRECT_PROMPT_KWARGS)
    proactive = prompt_service.build_rendered_proactive_prompt(**PROACTIVE_PROMPT_KWARGS)

    for rendered in (direct, proactive):
        assert "外部具体数值" in rendered.text
        assert "排名" in rendered.text
        assert "收入" in rendered.text
        assert "增长率" in rendered.text
        assert "先核实实体" in rendered.text
        assert "证据不足" in rendered.text or "弱证据" in rendered.text
```

- [ ] **Step 2: Run focused prompt-service tests**

Run:

```bash
./venv/bin/python -m pytest tests/test_prompt_service_module.py -q
```

Expected: all prompt-service tests PASS.

- [ ] **Step 3: Run syntax check**

Run:

```bash
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
```

Expected: command exits successfully with no output.

---

### Task 6: Optional full regression and final review

**Files:**
- No expected file changes.

**Interfaces:**
- Consumes: completed prompt/test changes from Tasks 1–5.
- Produces: final verification notes for handoff.

- [ ] **Step 1: Run full regression if practical**

Run:

```bash
./venv/bin/python -m pytest tests -q
```

Expected: PASS, or report any failure accurately with whether it appears related to this prompt-only change. Prior historical notes mention an OCR/proactive failure unrelated to search prompt wording; do not hide or reclassify failures without evidence.

- [ ] **Step 2: Review rendered prompt invariants via tests**

Confirm the focused tests prove:

```text
Direct prompt: contains any-search-skill, contains single-turn contract, contains no <SILENT>.
Proactive prompt: contains any-search-skill, contains single-turn contract, contains exactly one <SILENT>.
Both prompts: retain external metric evidence gate.
```

- [ ] **Step 3: Prepare final implementation summary**

Use this format in the final handoff:

```text
Implemented prompt-only single-turn search contract.
Changed:
- qq_hermes_bridge/prompt_service.py
- tests/test_prompt_service_module.py

Verified:
- ./venv/bin/python -m pytest tests/test_prompt_service_module.py -q
- ./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py

Not run:
- ./venv/bin/python -m pytest tests -q (reason if skipped)
```

Do not commit unless the user explicitly asks.

---

## Self-Review

- Spec coverage: The plan covers direct search/no-search decisions, proactive silence-first behavior, forbidden interim replies, evidence-gate preservation, content-safe diagnostics, and test/verification commands.
- Placeholder scan: No TBD/TODO placeholders remain; all code snippets and commands are concrete.
- Type consistency: The only new interface is `SEARCH_SINGLE_TURN_CONTRACT_RULES: tuple[str, ...]`, consumed by direct and proactive prompt body construction.
- Scope check: The plan intentionally excludes runtime search orchestration, delayed follow-up queues, proactive trigger changes, and logging changes.
