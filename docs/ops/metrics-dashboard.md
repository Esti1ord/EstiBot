# qq-hermes online smoke, dashboard, and alerts

This checklist is for post-deploy verification. It avoids raw chat content,
prompt text, model output, OCR text, tokens, cookies, provider URLs, and local
secret config paths.

## Smoke checklist

Run the scripted smoke after deploy:

```bash
./venv/bin/python scripts/ops/smoke_check.py --base-url http://127.0.0.1:18765
```

For CI or hosts without systemd/docker access, run only HTTP/privacy checks:

```bash
./venv/bin/python scripts/ops/smoke_check.py --skip-system --privacy-artifact /tmp/qq-hermes-metrics.txt
```

The script returns JSON with one entry per check:

- `systemd_service` — `qq-hermes-bridge.service` is active.
- `napcat_container` — a NapCat container is visible.
- `health` — `/health` returns a healthy response.
- `metrics` — `/metrics` returns Prometheus text and passes the privacy gate.
- `test_endpoint` — `/test` is reachable or safely rejects the method.
- `privacy_gate` — optional release artifact scan.

Manual group-message smoke should still be tiny and only in an internal test
group: one direct text, one image direct, and one proactive candidate.

## Dashboard panels

Prometheus/Grafana panels should focus on these low-cardinality metrics:

- Message routing: `sum by (route, result) (rate(qq_hermes_messages_total[5m]))`
- Replies: `sum by (type, status) (rate(qq_hermes_replies_total[5m]))`
- Reply latency P90: `histogram_quantile(0.90, sum by (le, type) (rate(qq_hermes_reply_duration_seconds_bucket[5m])))`
- Queue wait P90: `histogram_quantile(0.90, sum by (le, type) (rate(qq_hermes_queue_wait_seconds_bucket[5m])))`
- Queue depth: `max by (type) (qq_hermes_queue_size)`
- Hermes timeout/error rate: `sum by (status, type) (rate(qq_hermes_hermes_call_duration_seconds_count[5m]))`
- Send status: `sum by (status) (rate(qq_hermes_sends_total[5m]))`
- OCR status: `sum by (type, status) (rate(qq_hermes_ocr_duration_seconds_count[5m]))`
- Prompt truncation: `sum by (type) (rate(qq_hermes_prompt_truncated_sections_count[5m]))`
- Proactive skips: `sum by (status) (rate(qq_hermes_proactive_skips_total[5m]))`
- Direct coalescing: `sum by (status) (rate(qq_hermes_direct_coalesced_total[5m]))`

Keep `PROMETHEUS_INCLUDE_GROUP_ID_LABEL=false` unless debugging a local private
instance. Do not graph labels or values derived from chat text, prompts, user
identifiers, image URLs, provider responses, tokens, or cookies.

## Release privacy gate

Before publishing logs, metrics snapshots, admin state, or dashboard exports:

```bash
./venv/bin/python scripts/ops/privacy_gate.py /path/to/artifact.json
```

The gate fails on common prompt/secret leakage markers and secret-like patterns.
