"""Native dependency regressions and startup wiring, with invented data only."""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

import pytest


ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("version,expected", [
    ((3, 45, 1), True), ((3, 50, 4), True), ((3, 51, 0), False),
    ((3, 51, 1), False), ((3, 51, 2), True), ((3, 51, 3), True), ((3, 52, 0), True),
])
def test_deadlock_version_gate(version, expected):
    assert load("check-sqlite-runtime").check(version) is expected


def test_source_checksum_precedes_compilation(monkeypatch):
    installer = load("install-sqlite-runtime")
    source = b"invented source"
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr(installer.ARCHIVE + "/sqlite3.c", source)
        archive.writestr("../../unwanted", b"not extracted")
    with pytest.raises(ValueError, match="checksum"):
        installer.verified_source(data.getvalue())
    monkeypatch.setattr(installer, "SOURCE_SHA3", hashlib.sha3_256(source).hexdigest())
    assert installer.verified_source(data.getvalue()) == source


def test_bad_version_preflight_does_not_start_app(tmp_path):
    shim = tmp_path / "sqlite3.py"
    shim.write_text("sqlite_version_info=(3,51,0)\nsqlite_version='3.51.0'\n")
    (tmp_path / "scripts").mkdir()
    shutil.copy(ROOT / "scripts/check-sqlite-runtime.py", tmp_path / "scripts")
    env = {**os.environ, "QQ_HERMES_BASE_DIR": str(tmp_path), "QQ_HERMES_PYTHON": sys.executable,
           "PYTHONPATH": str(tmp_path)}
    result = subprocess.run(["bash", str(ROOT / "start-bridge.sh")], env=env,
                            capture_output=True, text=True, timeout=10)
    assert result.returncode == 1
    assert "WAL deadlock" in result.stderr
    assert not (tmp_path / "logs").exists()


def test_start_loads_local_library_for_preflight_and_application(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "deploy/sqlite/.runtime").mkdir(parents=True)
    # An empty placeholder is deliberately not a real native library. The
    # dynamic loader warns, but the recorder captures the selected environment.
    library = tmp_path / "deploy/sqlite/.runtime/libsqlite3.so.0"
    library.touch()
    calls = tmp_path / "calls.jsonl"
    python = tmp_path / "python"
    python.write_text(f"#!{sys.executable}\nimport json,os,sys\n"
                      f"with open({str(calls)!r}, 'a') as f:\n"
                      " f.write(json.dumps([sys.argv[1:],os.environ.get('LD_PRELOAD')])+'\\n')\n")
    python.chmod(0o755)
    env = {**os.environ, "QQ_HERMES_BASE_DIR": str(tmp_path), "QQ_HERMES_PYTHON": str(python)}
    result = subprocess.run(["bash", str(ROOT / "start-bridge.sh")], env=env,
                            capture_output=True, text=True, timeout=10)
    assert result.returncode == 0
    entries = [json.loads(line) for line in calls.read_text().splitlines()]
    assert len(entries) == 2
    assert entries[0][0] == [str(tmp_path / "scripts/check-sqlite-runtime.py")]
    assert entries[1][0][:3] == ["-m", "uvicorn", "bridge:app"]
    assert all(entry[1].split(":")[0] == str(library) for entry in entries)


def test_native_wal_concurrency_progresses():
    env = os.environ.copy()
    library = ROOT / "deploy/sqlite/.runtime/libsqlite3.so.0"
    if library.is_file():
        env["LD_PRELOAD"] = ":".join(filter(None, (str(library), env.get("LD_PRELOAD"))))
    result = subprocess.run([sys.executable, str(ROOT / "scripts/probe-sqlite-concurrency.py"),
                             "--seconds", "3"], env=env, capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(result.stdout)
    assert report["status"] == "ok"
    assert report["workers_progressed"] == 16
    assert report["errors"] == 0
