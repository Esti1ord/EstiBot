"""Offline checks for boot independence and the operator's transport status."""
import configparser
import json
import os
from pathlib import Path
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]


def test_bridge_boot_has_no_docker_clock_or_login_precondition():
    unit = configparser.ConfigParser(interpolation=None)
    unit.read(ROOT / "deploy/systemd/user/qq-bot.service")
    assert unit["Install"]["WantedBy"] == "default.target"
    assert unit["Service"]["ExecStart"] == "%h/qq-hermes/start-bridge.sh"
    assert unit["Service"]["Restart"] == "always"
    assert unit["Unit"]["StartLimitIntervalSec"] == "0"
    assert not any(key.lower().startswith("execstartpre") for key in unit["Service"])
    assert not any(key.lower().startswith("execstartpost") for key in unit["Service"])
    source = (ROOT / "deploy/systemd/user/qq-bot.service").read_text()
    assert "timedatectl" not in source
    assert "docker info" not in source


def run_status(tmp_path, *, reverse, response, container_running=True):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    calls = tmp_path / "calls.jsonl"
    shim = """#!/usr/bin/env python3
import json, os, pathlib, sys
name = pathlib.Path(sys.argv[0]).name
args = sys.argv[1:]
with open(os.environ['FAKE_CALLS'], 'a') as out:
    out.write(json.dumps([name, *args]) + '\\n')
if name == 'curl':
    if args[-1].endswith('/health'):
        print('{"ok": true}')
    else:
        print(os.environ['FAKE_STATUS'])
elif name == 'docker':
    if args[0] == 'info':
        sys.exit(1)
    if args[0] == 'ps' and '--format' in args:
        if '-a' in args:
            running = os.environ['FAKE_CONTAINER_RUNNING'] == 'true'
            print('name=napcat status=' + ('Up 1 minute' if running else 'Exited (0)') + ' ports=')
            if args[args.index('--filter') + 1] == 'name=napcat':
                print('name=napcat-rollback status=Up 1 minute ports=')
        else:
            print('napcat')
    if args[0] == 'cp':
        pathlib.Path(args[-1]).write_bytes(b'fake-qr')
elif name == 'timedatectl':
    sys.exit(1)
"""
    for name in ("curl", "docker", "systemctl", "timedatectl"):
        path = bin_dir / name
        path.write_text(shim)
        path.chmod(0o755)
    env = {
        **os.environ,
        "PATH": str(bin_dir) + ":" + os.environ["PATH"],
        "QQ_HERMES_BASE_DIR": str(tmp_path),
        "ONEBOT_REVERSE_WS_ENABLED": "true" if reverse else "false",
        "ONEBOT_ACCESS_TOKEN": "fake-private-token",
        "ONEBOT_HTTP_URL": "http://127.0.0.1:3000",
        "BRIDGE_URL": "http://127.0.0.1:18765/health",
        "DOCKER": "docker",
        "NAPCAT_CONTAINER": "napcat",
        "FAKE_CALLS": str(calls),
        "FAKE_STATUS": json.dumps(response),
        "FAKE_CONTAINER_RUNNING": "true" if container_running else "false",
    }
    result = subprocess.run(
        ["bash", str(ROOT / "check-status.sh")],
        env=env, text=True, capture_output=True, timeout=10,
    )
    commands = [json.loads(line) for line in calls.read_text().splitlines()]
    return result, commands


@pytest.mark.parametrize(
    "connected,online,success",
    [(True, True, True), (True, False, False), (False, False, False)],
)
def test_reverse_status_uses_bridge_without_http_or_time_gate(
    tmp_path, connected, online, success,
):
    result, commands = run_status(
        tmp_path, reverse=True,
        response={"enabled": True, "connected": connected, "online": online},
    )
    assert result.returncode == (0 if success else 1), result.stdout
    urls = [command[-1] for command in commands if command[0] == "curl"]
    assert urls == [
        "http://127.0.0.1:18765/health",
        "http://127.0.0.1:18765/onebot/v11/status",
    ]
    assert not any(command[0] == "timedatectl" for command in commands)
    assert not any(command[:2] == ["docker", "info"] for command in commands)
    filtered = [command for command in commands if command[:2] == ["docker", "ps"] and "--filter" in command]
    assert filtered
    assert all(command[command.index("--filter") + 1] == "name=^/napcat$" for command in filtered)
    assert "fake-private-token" not in result.stdout
    copied = any(command[:2] == ["docker", "cp"] for command in commands)
    assert copied is (not online)
    if not online:
        assert (tmp_path / "napcat-login/qrcode.png").stat().st_mode & 0o777 == 0o600


def test_http_status_still_supports_legacy_transport(tmp_path):
    result, commands = run_status(
        tmp_path, reverse=False,
        response={"status": "ok", "data": {"online": True, "good": True}},
    )
    assert result.returncode == 0, result.stdout
    assert [command[-1] for command in commands if command[0] == "curl"][-1] == (
        "http://127.0.0.1:3000/get_status"
    )


def test_running_rollback_cannot_mask_stopped_main_container(tmp_path):
    result, _ = run_status(
        tmp_path, reverse=True, container_running=False,
        response={"enabled": True, "connected": True, "online": True},
    )
    assert result.returncode == 1
    assert "[FAIL] NapCat container not running" in result.stdout


@pytest.mark.parametrize("reverse", [True, False])
def test_auth_failure_is_unhealthy_without_exposing_token_or_response(tmp_path, reverse):
    result, _ = run_status(
        tmp_path, reverse=reverse,
        response={"detail": "token verify failed fake-private-token"},
    )
    assert result.returncode == 1
    assert "fake-private-token" not in result.stdout
    assert '"detail"' not in result.stdout
