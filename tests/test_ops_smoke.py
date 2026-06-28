import json
import subprocess
import sys
from pathlib import Path

from scripts.ops import privacy_gate, smoke_check

REPO_ROOT = Path(__file__).resolve().parents[1]
PRIVACY_GATE = REPO_ROOT / "scripts" / "ops" / "privacy_gate.py"
SMOKE_CHECK = REPO_ROOT / "scripts" / "ops" / "smoke_check.py"
ALERTS = REPO_ROOT / "configs" / "prometheus" / "qq-hermes-alerts.yml"
DASHBOARD_DOC = REPO_ROOT / "docs" / "ops" / "metrics-dashboard.md"


def test_privacy_gate_passes_safe_metrics_and_fails_secret_like_text(tmp_path):
    safe = tmp_path / "metrics.txt"
    safe.write_text('qq_hermes_sends_total{status="ok"} 1\n', encoding="utf-8")
    leaky = tmp_path / "leaky.txt"
    leaky.write_text("Authorization: Bearer secret-token-value\n", encoding="utf-8")

    assert privacy_gate.scan_paths([safe]) == []
    findings = privacy_gate.scan_paths([leaky])

    assert findings
    assert findings[0].path == str(leaky)
    assert findings[0].line == 1


def test_privacy_gate_cli_is_release_gate(tmp_path):
    artifact = tmp_path / "artifact.txt"
    artifact.write_text("rendered admin state without private values\n", encoding="utf-8")

    passed = subprocess.run([sys.executable, str(PRIVACY_GATE), str(artifact)], check=False, capture_output=True, text=True)
    assert passed.returncode == 0
    assert json.loads(passed.stdout)["ok"] is True

    artifact.write_text("/home/roxy/.hermes/config.yaml\n", encoding="utf-8")
    failed = subprocess.run([sys.executable, str(PRIVACY_GATE), str(artifact)], check=False, capture_output=True, text=True)
    assert failed.returncode == 1
    payload = json.loads(failed.stdout)
    assert payload["ok"] is False
    assert payload["failure_count"] == 1


def test_smoke_check_can_run_privacy_only_without_system_or_http(tmp_path):
    artifact = tmp_path / "metrics.txt"
    artifact.write_text('qq_hermes_messages_total{route="direct",result="queued"} 1\n', encoding="utf-8")

    completed = subprocess.run(
        [
            sys.executable,
            str(SMOKE_CHECK),
            "--skip-system",
            "--skip-http",
            "--privacy-artifact",
            str(artifact),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert completed.returncode == 0
    payload = json.loads(completed.stdout)
    assert payload["ok"] is True
    assert payload["total"] == 1
    assert payload["checks"][0]["name"] == "privacy_gate"


def test_smoke_check_redacts_details_and_reports_failures(tmp_path):
    artifact = tmp_path / "leaky.txt"
    artifact.write_text("API key: sk-test-secret-value\n", encoding="utf-8")

    completed = subprocess.run(
        [sys.executable, str(SMOKE_CHECK), "--skip-system", "--skip-http", "--privacy-artifact", str(artifact)],
        check=False,
        capture_output=True,
        text=True,
    )

    assert completed.returncode == 1
    payload = json.loads(completed.stdout)
    assert payload["ok"] is False
    assert payload["failed"] == 1
    assert payload["checks"][0]["metadata"]["path"] == str(artifact)


def test_smoke_check_http_helpers_enforce_metrics_privacy(monkeypatch):
    def fake_http_get(url, *, timeout=3.0):
        return 200, "text/plain", "qq_hermes_messages_total 1\nBRIDGE_INBOUND_TOKEN\n"

    monkeypatch.setattr(smoke_check, "http_get", fake_http_get)

    ok, detail, metadata = smoke_check.check_metrics("http://127.0.0.1:18765", 1.0)

    assert ok is False
    assert detail == "metrics privacy gate failed"
    assert metadata["finding_count"] == 1


def test_alert_rules_and_dashboard_cover_phase5_requirements():
    alerts = ALERTS.read_text(encoding="utf-8")
    dashboard = DASHBOARD_DOC.read_text(encoding="utf-8")

    for required in [
        "QQHermesBridgeDown",
        "QQHermesQueueBacklog",
        "QQHermesModelTimeoutSpike",
        "QQHermesSendFailureSpike",
        "QQHermesOCRFailureSpike",
    ]:
        assert required in alerts

    for required in [
        "scripts/ops/smoke_check.py",
        "qq_hermes_queue_size",
        "qq_hermes_sends_total",
        "qq_hermes_ocr_duration_seconds_count",
        "scripts/ops/privacy_gate.py",
    ]:
        assert required in dashboard
