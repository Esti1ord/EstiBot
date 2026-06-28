# Quality Guidelines

> Code quality standards for backend development.

---

## Overview

Backend command modules must be usable from a normal checkout without private,
gitignored runtime data. Runtime data files may customize behavior, but they must
not be the only source of core command contracts.

---

## Required Patterns

### Scenario: JRRP fortune grading defaults

#### 1. Scope / Trigger

- Trigger: Changing `qq_hermes_bridge/jrrp.py`, the `jrrp` command reply, or
  `jrrp_results.json` override handling.
- Why: `jrrp_results.json` is gitignored runtime data. A normal install must
  still produce every fortune grade instead of collapsing to a single fallback.

#### 2. Signatures

```python
DEFAULT_RESULTS: dict[str, Any]

def level_for_score(results: dict[str, Any], score: int) -> dict[str, Any]: ...
```

`build_jrrp_reply(...)` should keep calling `level_for_score()` instead of
reimplementing score-range selection.

#### 3. Contracts

- Built-in defaults must cover all score ranges:
  - `天选之人`: `100`
  - `大吉`: `90-99`
  - `中吉`: `75-89`
  - `小吉`: `60-74`
  - `平`: `40-59`
  - `小凶`: `20-39`
  - `凶`: `5-19`
  - `大凶`: `0-4`
- `jrrp_results.json` remains local runtime data and must not be committed.
- Valid custom `results["levels"]` entries override built-in defaults for scores
  they match.
- Missing, malformed, or unmatched custom levels fall back to built-in defaults,
  not to only `平`.
- A level entry is usable only when it is a dict with `name`, `min`, and `max`,
  and `int(min) <= int(max)`.

#### 4. Validation & Error Matrix

| Condition | Expected behavior |
|---|---|
| `results` is `{}` or not a dict | Use built-in `DEFAULT_RESULTS["levels"]` |
| `results["levels"]` missing/not a list | Use built-in defaults |
| Custom level has non-integer `min`/`max` | Ignore that entry and keep searching |
| Custom level has `min > max` | Ignore that entry and keep searching |
| Custom levels are valid but do not match `score` | Use matching built-in default |
| Built-in defaults are unexpectedly unmatched | Return final safe `DEFAULT_LEVEL` |

#### 5. Good/Base/Bad Cases

- Good: `level_for_score({}, 100)["name"] == "天选之人"`.
- Base: A local custom level like `{"name": "测试吉", "min": 50, "max": 50}`
  returns `测试吉` for score `50`.
- Bad: Falling back to `DEFAULT_LEVEL` directly whenever `jrrp_results.json` is
  missing, because that makes all scores render as `平`.

#### 6. Tests Required

- Unit tests for boundary scores:
  `0, 4, 5, 19, 20, 39, 40, 59, 60, 74, 75, 89, 90, 99, 100`.
- Unit tests that invalid custom results fall back to built-in grades.
- Unit tests that valid custom levels override defaults.
- Unit tests that unmatched custom ranges fall back to built-ins.
- Focused command tests should keep passing for once-per-day state behavior and
  bridge-level `jrrp` replies.

#### 7. Wrong vs Correct

##### Wrong

```python
def level_for_score(results: dict[str, Any], score: int) -> dict[str, Any]:
    levels = results.get("levels") if isinstance(results, dict) else None
    if isinstance(levels, list):
        for level in levels:
            ...
    return DEFAULT_LEVEL  # Only 平 when runtime JSON is absent.
```

##### Correct

```python
def level_for_score(results: dict[str, Any], score: int) -> dict[str, Any]:
    levels = results.get("levels") if isinstance(results, dict) else None
    return (
        _matching_level(levels, score)
        or _matching_level(DEFAULT_RESULTS["levels"], score)
        or DEFAULT_LEVEL
    )
```

---

## Scenario: Safe local test report runner

### 1. Scope / Trigger

- Trigger: Adding or changing scripts that collect benchmark, eval, smoke, or
  privacy-gate outputs into local report artifacts.
- Why: Test reports may contain non-boolean metrics, local paths, deployment
  details, or accidentally captured prompts/URLs/tokens. The default contract must
  be useful for comparison while safe to run from CI or a developer checkout.

### 2. Signatures

```python
DEFAULT_REPORT_DIR: str = "test_results"

@dataclass
class CommandSpec:
    name: str
    kind: str
    command: list[str]
    output_type: str = "text"
    required_script: str | None = None

def safe_env() -> dict[str, str]: ...
def sanitize_json(value: Any) -> Any: ...
def parse_json_from_output(stdout: str) -> Any | None: ...
def run_spec(spec: CommandSpec, repo_root: Path, artifact_dir: Path, timeout_s: int) -> dict[str, Any]: ...
def main(argv: list[str] | None = None) -> int: ...
```

### 3. Contracts

- Default artifact root is `test_results/`, which must remain gitignored.
- One run writes to `test_results/<run-id>/` unless `--output-dir` overrides it.
- Non-boolean collectors write separate sanitized JSON files and record their paths
  in `summary.json`.
- Boolean checks are brief: status, duration, return code, and redacted stdout/stderr
  tails only; they must not create full JSON log artifacts.
- Safe environment must set:
  - `QQ_HERMES_TEST_SAFE_MODE=1`
  - `QQ_HERMES_NO_NETWORK=1`
  - `PROMETHEUS_INCLUDE_GROUP_ID_LABEL=false`
  - `OCR_EXTERNAL_PROVIDER_ALLOWED=false`
- Child-process environment variables whose names look like tokens, API keys,
  secrets, passwords, cookies, or authorization headers must be removed.
- JSON artifact sanitization must redact key names that imply prompts, raw content,
  URLs, OCR text, message text, provider URLs, tokens, cookies, passwords, or API
  keys.
- `parse_json_from_output()` must support tools that print diagnostic JSON lines
  before the final result by selecting the last valid JSON line before falling back
  to whole-output parsing.

### 4. Validation & Error Matrix

| Condition | Expected behavior |
|---|---|
| Optional collector script is missing | Mark run `skipped` with `reason: script_missing` |
| Collector exits non-zero | Mark run `failed`; still write sanitized artifact if available |
| Collector times out | Mark run `timeout` with redacted stdout/stderr tails |
| Collector prints multiple JSON lines | Use the last valid JSON line as the non-boolean payload |
| Collector output is not parseable JSON | Store sanitized `stdout`/`stderr` wrapper |
| Boolean check prints secrets or URLs | Store only redacted tails in `summary.json` |
| User needs private deployment/eval choices | Write human adaptation JSON and Markdown files, not auto-filled secrets |

### 5. Good/Base/Bad Cases

- Good: benchmark output with a runtime diagnostic line followed by metrics yields
  keys such as `duration_ms`, `p90_ms`, `throughput_per_s`, and `queue_wait_p90_ms`.
- Base: `--skip-boolean-checks` still runs non-boolean collectors and writes the
  human adaptation files.
- Bad: requiring `--safe-mode` or `--json` flags on scripts that do not support
  them; wrappers must invoke each existing script's real safe options.
- Bad: storing full pytest logs or raw model/prompt/OCR/chat text in report files.

### 6. Tests Required

- Unit tests that a run writes `summary.json`, `report.md`, per-collector JSON, and
  human adaptation JSON/Markdown.
- Tests that URL, API-key, prompt/raw-content, and token-like data are redacted from
  all generated artifacts.
- Tests that missing optional collectors are recorded as skipped rather than failing
  the whole runner.
- Tests that boolean checks only keep redacted brief tails and do not create separate
  JSON artifacts.
- Regression test or smoke run proving multi-line JSON stdout parses the final
  metrics payload, not a raw stdout/stderr wrapper.

### 7. Wrong vs Correct

#### Wrong

```python
payload = json.loads(stdout)  # Fails when a runtime JSON log precedes metrics.
command = [python, "scripts/ops/smoke_check.py", "--safe-mode", "--json"]
```

#### Correct

```python
payload = parse_json_from_output(stdout)
command = [
    python,
    "scripts/ops/smoke_check.py",
    "--skip-system",
    "--skip-http",
    "--privacy-artifact",
    "docs/ops/metrics-dashboard.md",
]
```


- Do not make a user-facing command's core behavior depend solely on a
  gitignored local data file.
- Do not duplicate JRRP grade-range parsing in runtime or handler code; use
  `level_for_score()` as the single selection point.

---

## Testing Requirements

- For command modules with built-in fallbacks plus local overrides, test both the
  no-runtime-data path and the valid-custom-override path.
- Boundary-based grading/routing logic must test every range boundary, not just a
  representative midpoint.

---

## Code Review Checklist

- [ ] Does the command still work from a clean checkout without private runtime
      data files?
- [ ] Are local overrides additive/customizing rather than required for core
      behavior?
- [ ] Are all boundary scores or routing thresholds covered by focused tests?
- [ ] Are gitignored runtime data files kept out of commits?
