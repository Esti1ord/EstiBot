import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEPLOY = ROOT / "deploy" / "searxng"


def test_local_searxng_deployment_is_loopback_only_and_secret_free():
    compose = (DEPLOY / "compose.yml").read_text(encoding="utf-8")
    settings = (DEPLOY / "settings.yml.example").read_text(encoding="utf-8")
    env_example = (DEPLOY / ".env.example").read_text(encoding="utf-8")

    assert "ghcr.io/searxng/searxng" in compose
    assert "searxng:latest" not in compose
    assert "@sha256:" in compose
    assert '127.0.0.1:${SEARXNG_HOST_PORT:-18888}:8080' in compose
    assert "0.0.0.0:${SEARXNG_HOST_PORT" not in compose
    assert "no-new-privileges:true" in compose
    assert "SSL_CERT_FILE: /etc/ssl/certs/qq-hermes-host-ca.crt" in compose
    assert "host-ca-certificates.crt:/etc/ssl/certs/qq-hermes-host-ca.crt:ro" in compose
    assert "SEARXNG_SECRET:" not in compose
    assert "env_file:" not in compose
    assert "- json" in settings
    assert "keep_only:" in settings
    for engine in ("naver", "yandex"):
        assert f"- {engine}" in settings
    assert settings.count("disabled: false") == 2
    assert "verify: /etc/ssl/certs/qq-hermes-host-ca.crt" in settings
    assert 'secret_key: "__SEARXNG_SECRET__"' in settings
    assert env_example.rstrip().endswith("SEARXNG_SECRET=")
    assert "searxng:latest" not in env_example
    assert "@sha256:" in env_example
    ignored = subprocess.run(
        [
            "git", "check-ignore",
            str(DEPLOY / ".env"),
            str(DEPLOY / "settings.yml"),
            str(DEPLOY / "host-ca-certificates.crt"),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert len(ignored.stdout.splitlines()) == 3


def test_local_searxng_operator_script_has_valid_shell_and_content_safe_output_contract():
    script = ROOT / "scripts" / "searxng-local.sh"

    subprocess.run(["bash", "-n", str(script)], check=True)
    source = script.read_text(encoding="utf-8")

    assert "status=ok rounds=2 min_result_count=" in source
    assert "--output \"$output\"" in source
    assert "cat \"$output\"" not in source
    assert "smoke_empty_results" in source
    assert "smoke_unresponsive_engine" in source
    assert "SSL_NO_VERIFY" not in source
    assert "SEARXNG_SECRET=%s" in source
    assert "searxng:latest" not in source
    assert "@sha256:" in source
    assert "umask 077" in source
    assert "printf 'SEARXNG_SECRET=%s" not in source.replace(
        "printf 'SEARXNG_SECRET=%s\\n' \"$secret\"", ""
    )
