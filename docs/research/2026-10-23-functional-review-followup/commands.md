# Round-two review verification commands

Run from the repository root. All cases use invented data/temporary storage and
mocked providers. No production service restart or provider request is needed.
The first invocation deliberately retains the first review's GROUP_IDS inputs;
the second uses the previous implementation audit's synthetic target group.

## Modules named by the appended review

```bash
GROUP_IDS=975805598,1079839771 ./venv/bin/python -m pytest \
  tests/test_role_policy_selection.py tests/test_conversation_voice.py \
  tests/test_direct_reply_inflight.py tests/test_context_summarization.py \
  tests/test_proactive_speaking.py tests/test_ocr_local_angle_benchmark.py \
  tests/test_ocr_local_det_side_benchmark.py tests/test_ocr_local_two_tile_benchmark.py \
  -q --tb=short --junitxml=/tmp/qq-hermes-review-followup-targeted.xml \
  > /tmp/qq-hermes-review-followup-targeted.log 2>&1
```

Exit 0; **183 passed in 123.49s**. Online modules: 117; OCR modules: 66.
There were no failed, error or skipped cases in this invocation.

## Contracts referenced by the review

```bash
GROUP_IDS=101,202 TARGET_GROUP_ID=101 ./venv/bin/python -m pytest \
  tests/test_text_transport_http.py::test_naturalness_direct_budget_caps_primary_fallback_and_retry_at_two_provider_calls \
  tests/test_admin_routes.py::test_phase9_admin_persona_updates_legacy_custom_prompt_path_then_resets \
  tests/test_persona_service.py tests/test_history_query.py tests/test_history_runtime.py \
  tests/test_memory_tools.py tests/test_page_fetch_module.py \
  tests/test_page_fetch_large_pages.py tests/test_commands_module.py \
  -q --tb=short --junitxml=/tmp/qq-hermes-review-followup-contracts.xml \
  > /tmp/qq-hermes-review-followup-contracts.log 2>&1
```

Exit 0; **86 passed in 3.42s**. No failed, error or skipped cases.

## Additional offline probes and environment fingerprint

Run after the two pytest invocations so their JUnit files exist:

```bash
./venv/bin/python docs/research/2026-10-23-functional-review-followup/verify_followup.py \
  > /tmp/qq-hermes-review-followup-probes.json
```

The probe uses both default and explicit persona paths with real PersonaService
replace operations, a mocked SafePageFetcher through SearchRuntime.read_url_tool,
the actual command parser, installed package versions and the benchmark font hash.
Only booleans, versions, hashes and test counts persist in evidence.json; no raw
persona, URL, page content, environment dump or runtime chat is stored there.
The recorded source hashes and HEAD identify the inspected implementation.

The two earlier executions while constructing this new probe required fixes to
the probe itself: provide required SearchConfig fields, and inspect
outcome.rendered_context rather than the intentionally content-free object repr.
The final probe exits 0 and confirms both short paragraphs reach model context.
These probe construction errors were not product failures or included in pytest
counts.

## Next implementation phase: one complete run

Suggested command, **not executed in this round**:

```bash
GROUP_IDS=101,202 TARGET_GROUP_ID=101 ./venv/bin/python -m pytest tests \
  -q --tb=short --junitxml=/tmp/qq-hermes-review-followup-full.xml \
  > /tmp/qq-hermes-review-followup-full.log 2>&1
```

Capture the exit code as well as XML, the environment fingerprint and all failed
nodeids. Compare identities with the existing 18-case inventory in
`.trellis/tasks/10-22-functional-review-improvements/research/final-audit/suite-comparison.json`.
Do not infer an all-green full run from targeted successes or use lastfailed to
classify a different invocation.
