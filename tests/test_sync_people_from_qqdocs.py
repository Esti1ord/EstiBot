import importlib.util
import json
import os
import sqlite3
import stat
import subprocess
import tempfile
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "sync_people_from_qqdocs.py"
WRAPPER_PATH = Path(__file__).resolve().parents[1] / "scripts" / "sync_people_1079839771_from_qqdocs.sh"
LOAD_ENV_PATH = Path(__file__).resolve().parents[1] / "scripts" / "load_env.sh"
SERVICE_PATH = Path(__file__).resolve().parents[1] / "deploy" / "systemd" / "user" / "qq-hermes-people-sync.service"
TIMER_PATH = Path(__file__).resolve().parents[1] / "deploy" / "systemd" / "user" / "qq-hermes-people-sync.timer"


def load_sync_module():
    spec = importlib.util.spec_from_file_location("sync_people_from_qqdocs_under_test", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def make_cookie_db(path: Path, rows: list[tuple[str, str, str]]) -> None:
    con = sqlite3.connect(path)
    try:
        con.execute("create table moz_cookies (host text, name text, value text)")
        con.executemany("insert into moz_cookies values (?, ?, ?)", rows)
        con.commit()
    finally:
        con.close()


def test_file_id_from_doc_url_decodes_markdown_token():
    sync = load_sync_module()

    assert sync.file_id_from_doc_url("https://docs.qq.com/markdown/DV2JWUGFEbUZKaVVD?") == "300000000$WbVPaDmFJiUC"
    assert sync.file_id_from_doc_url("https://docs.qq.com/markdown/DV3ZkWmV3bFRidnhj?") == "300000000$WvdZewlTbvxc"


def test_file_id_from_doc_url_rejects_non_markdown_url():
    sync = load_sync_module()

    with pytest.raises(ValueError):
        sync.file_id_from_doc_url("https://docs.qq.com/doc/not-markdown")


def test_load_cookie_header_uses_private_temp_copy_and_cleans_up(tmp_path, monkeypatch):
    sync = load_sync_module()
    cookie_db = tmp_path / "firefox-cookies.sqlite"
    make_cookie_db(
        cookie_db,
        [
            ("docs.qq.com", "doc_sid", "abc"),
            (".qq.com", "qq_token", "def"),
            ("example.com", "ignored", "bad"),
        ],
    )
    created_tempdirs = []
    real_temporary_directory = tempfile.TemporaryDirectory

    def tracked_temporary_directory(*args, **kwargs):
        kwargs.setdefault("dir", tmp_path)
        td = real_temporary_directory(*args, **kwargs)
        created_tempdirs.append(Path(td.name))
        return td

    monkeypatch.setattr(sync, "FIREFOX_COOKIES", cookie_db)
    monkeypatch.setattr(sync.tempfile, "TemporaryDirectory", tracked_temporary_directory)

    header = sync.load_cookie_header()

    assert "doc_sid=abc" in header
    assert "qq_token=def" in header
    assert "ignored=bad" not in header
    assert created_tempdirs
    assert all(not path.exists() for path in created_tempdirs)


def test_load_cookie_header_cleans_temp_copy_on_sqlite_error(tmp_path, monkeypatch):
    sync = load_sync_module()
    cookie_db = tmp_path / "firefox-cookies.sqlite"
    cookie_db.write_bytes(b"not sqlite")
    created_tempdirs = []
    real_temporary_directory = tempfile.TemporaryDirectory

    def tracked_temporary_directory(*args, **kwargs):
        kwargs.setdefault("dir", tmp_path)
        td = real_temporary_directory(*args, **kwargs)
        created_tempdirs.append(Path(td.name))
        return td

    monkeypatch.setattr(sync, "FIREFOX_COOKIES", cookie_db)
    monkeypatch.setattr(sync.tempfile, "TemporaryDirectory", tracked_temporary_directory)

    with pytest.raises(SystemExit):
        sync.load_cookie_header()

    assert created_tempdirs
    assert all(not path.exists() for path in created_tempdirs)


def test_load_cookie_header_fails_when_no_docs_or_qq_cookies(tmp_path, monkeypatch):
    sync = load_sync_module()
    cookie_db = tmp_path / "firefox-cookies.sqlite"
    make_cookie_db(cookie_db, [("example.com", "ignored", "bad")])
    monkeypatch.setattr(sync, "FIREFOX_COOKIES", cookie_db)

    with pytest.raises(SystemExit):
        sync.load_cookie_header()


@pytest.mark.parametrize(
    "payload",
    [
        ["private-root-payload"],
        {"retcode": 0, "result": "private-result-payload"},
    ],
)
def test_fetch_markdown_rejects_nonmapping_root_or_result_content_safely(monkeypatch, capsys, payload):
    sync = load_sync_module()

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return b"private-response-body"

    monkeypatch.setattr(sync, "load_cookie_header", lambda: "private-cookie-value")
    monkeypatch.setattr(sync.urllib.request, "urlopen", lambda *_args, **_kwargs: FakeResponse())
    monkeypatch.setattr(sync.json, "loads", lambda _raw: payload)

    with pytest.raises(SystemExit):
        sync.fetch_markdown()

    output = capsys.readouterr().out
    assert output == "people.md 自动同步失败：腾讯文档响应格式无效\n"
    assert "private" not in output
    assert "Traceback" not in output


def test_fetch_markdown_normalizes_nonmapping_meta_to_empty_dict(monkeypatch):
    sync = load_sync_module()

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return b"ignored"

    monkeypatch.setattr(sync, "load_cookie_header", lambda: "private-cookie-value")
    monkeypatch.setattr(sync.urllib.request, "urlopen", lambda *_args, **_kwargs: FakeResponse())
    monkeypatch.setattr(
        sync.json,
        "loads",
        lambda _raw: {"retcode": 0, "result": {"mark_down": "safe markdown", "meta": "private-meta"}},
    )

    markdown, meta = sync.fetch_markdown()

    assert markdown == "safe markdown"
    assert meta == {}


def test_target_wrapper_overrides_stale_routes_clears_file_id_and_falls_back_cookie_db(tmp_path):
    base = tmp_path / "repo"
    scripts = base / "scripts"
    scripts.mkdir(parents=True)
    (scripts / "load_env.sh").write_text(LOAD_ENV_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    missing_cookie = tmp_path / "missing.sqlite"
    (base / ".env").write_text(
        "\n".join(
            [
                "QQ_DOCS_PEOPLE_DOC_URL=https://stale.invalid/markdown/stale",
                f"QQ_DOCS_PEOPLE_TARGET={tmp_path / 'stale-people.md'}",
                f"QQ_DOCS_PEOPLE_STATE={tmp_path / 'stale-state.json'}",
                f"QQ_DOCS_PEOPLE_BACKUP_DIR={tmp_path / 'stale-backups'}",
                "QQ_DOCS_PEOPLE_FILE_ID=stale-file-id",
                f"QQ_DOCS_FIREFOX_COOKIES={missing_cookie}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    home = tmp_path / "home"
    known_cookie = home / "snap" / "firefox" / "common" / ".mozilla" / "firefox" / "oc6jt8qq.default" / "cookies.sqlite"
    known_cookie.parent.mkdir(parents=True)
    known_cookie.write_bytes(b"sqlite-placeholder")
    capture = tmp_path / "capture.json"
    fake_python = tmp_path / "fake-python"
    fake_python.write_text(
        """#!/usr/bin/env python3
import json
import os
from pathlib import Path

Path(os.environ["SYNC_CAPTURE"]).write_text(json.dumps({
    "doc": os.environ.get("QQ_DOCS_PEOPLE_DOC_URL"),
    "target": os.environ.get("QQ_DOCS_PEOPLE_TARGET"),
    "state": os.environ.get("QQ_DOCS_PEOPLE_STATE"),
    "backup": os.environ.get("QQ_DOCS_PEOPLE_BACKUP_DIR"),
    "cookie": os.environ.get("QQ_DOCS_FIREFOX_COOKIES"),
    "file_id_set": "QQ_DOCS_PEOPLE_FILE_ID" in os.environ,
}), encoding="utf-8")
""",
        encoding="utf-8",
    )
    fake_python.chmod(0o700)
    env = {key: value for key, value in os.environ.items() if not key.startswith("QQ_DOCS_")}
    env.update(
        {
            "HOME": str(home),
            "QQ_HERMES_BASE_DIR": str(base),
            "QQ_HERMES_PYTHON": str(fake_python),
            "SYNC_CAPTURE": str(capture),
        }
    )

    subprocess.run(["/usr/bin/bash", str(WRAPPER_PATH)], env=env, check=True, capture_output=True, text=True)
    selected = json.loads(capture.read_text(encoding="utf-8"))

    assert "stale" not in selected["doc"]
    assert "stale" not in selected["target"]
    assert "stale" not in selected["state"]
    assert "stale" not in selected["backup"]
    assert Path(selected["target"]).name == "people.md"
    assert Path(selected["state"]).name == ".people-doc-sync-state.json"
    assert Path(selected["backup"]).name == "backups"
    assert selected["cookie"] == str(known_cookie)
    assert selected["file_id_set"] is False


def test_atomic_write_private_preserves_previous_file_on_replace_failure(tmp_path, monkeypatch):
    sync = load_sync_module()
    target = tmp_path / "people.md"
    target.write_bytes(b"previous")

    def fail_replace(_source, _target):
        raise OSError("synthetic replace failure")

    monkeypatch.setattr(sync.os, "replace", fail_replace)

    with pytest.raises(OSError):
        sync.atomic_write_private(target, b"candidate")

    assert target.read_bytes() == b"previous"
    assert list(tmp_path.glob(".people.md.*.tmp")) == []


def test_main_writes_private_atomic_target_state_and_backup(tmp_path, monkeypatch, capsys):
    sync = load_sync_module()
    target = tmp_path / "group" / "people.md"
    state = target.with_name(".people-doc-sync-state.json")
    backups = target.parent / "backups"
    target.parent.mkdir(parents=True)
    target.write_text("previous\n", encoding="utf-8")
    monkeypatch.setattr(sync, "TARGET", target)
    monkeypatch.setattr(sync, "STATE", state)
    monkeypatch.setattr(sync, "BACKUP_DIR", backups)
    monkeypatch.setattr(sync, "fetch_markdown", lambda: ("## New\n- 关键词：friend\n", {"private": "ignored"}))

    sync.main()

    backup_files = list(backups.glob("people.md.*.autosync.bak"))
    assert target.read_text(encoding="utf-8") == "## New\n- 标签：friend\n"
    assert stat.S_IMODE(target.stat().st_mode) == 0o600
    assert stat.S_IMODE(state.stat().st_mode) == 0o600
    assert stat.S_IMODE(backups.stat().st_mode) == 0o700
    assert len(backup_files) == 1
    assert stat.S_IMODE(backup_files[0].stat().st_mode) == 0o600
    state_data = json.loads(state.read_text(encoding="utf-8"))
    assert set(state_data) == {"sha256", "synced_at", "chars", "sections"}
    output = capsys.readouterr().out
    assert str(tmp_path) not in output
    assert "private" not in output


def test_state_replace_failure_restores_exact_target_state_and_preexisting_backups(tmp_path, monkeypatch, capsys):
    sync = load_sync_module()
    target = tmp_path / "group" / "people.md"
    state = target.with_name(".people-doc-sync-state.json")
    backups = target.parent / "backups"
    backups.mkdir(parents=True)
    previous_target = b"previous-target\n"
    previous_state = b'{  "sha256": "old", "custom": true }\n'
    target.write_bytes(previous_target)
    state.write_bytes(previous_state)
    old_backup_a = backups / "people.md.old-a.autosync.bak"
    old_backup_b = backups / "people.md.old-b.autosync.bak"
    old_backup_a.write_bytes(b"older-a")
    old_backup_b.write_bytes(b"older-b")
    before_backups = {path.name: path.read_bytes() for path in backups.iterdir()}
    monkeypatch.setattr(sync, "TARGET", target)
    monkeypatch.setattr(sync, "STATE", state)
    monkeypatch.setattr(sync, "BACKUP_DIR", backups)
    monkeypatch.setattr(sync, "fetch_markdown", lambda: ("## candidate-private-content\n", {}))
    real_replace = sync.os.replace
    state_failure_raised = False

    def fail_first_state_replace(source, destination):
        nonlocal state_failure_raised
        if Path(destination) == state and not state_failure_raised:
            state_failure_raised = True
            raise OSError("synthetic state replace failure")
        return real_replace(source, destination)

    monkeypatch.setattr(sync.os, "replace", fail_first_state_replace)

    with pytest.raises(SystemExit):
        sync.main()

    assert state_failure_raised is True
    assert target.read_bytes() == previous_target
    assert state.read_bytes() == previous_state
    assert {path.name: path.read_bytes() for path in backups.iterdir()} == before_backups
    output = capsys.readouterr().out
    assert str(tmp_path) not in output
    assert "candidate-private-content" not in output
    assert "synthetic state replace failure" not in output


@pytest.mark.parametrize("link_kind", ["symlink", "hardlink"])
def test_target_links_are_rejected_before_read_without_touching_source(tmp_path, monkeypatch, capsys, link_kind):
    sync = load_sync_module()
    source = tmp_path / "source"
    source_bytes = b"source-private-content\n"
    source.write_bytes(source_bytes)
    target = tmp_path / "group" / "people.md"
    target.parent.mkdir(parents=True)
    if link_kind == "symlink":
        target.symlink_to(source)
    else:
        os.link(source, target)
    monkeypatch.setattr(sync, "TARGET", target)
    monkeypatch.setattr(sync, "STATE", target.with_name(".people-doc-sync-state.json"))
    monkeypatch.setattr(sync, "BACKUP_DIR", target.parent / "backups")
    monkeypatch.setattr(sync, "fetch_markdown", lambda: ("## candidate-private-content\n", {}))

    with pytest.raises(SystemExit):
        sync.main()

    assert source.read_bytes() == source_bytes
    assert target.exists()
    assert not (target.parent / "backups").exists()
    output = capsys.readouterr().out
    assert str(tmp_path) not in output
    assert "source-private-content" not in output
    assert "candidate-private-content" not in output


def test_state_symlink_is_rejected_before_target_changes(tmp_path, monkeypatch, capsys):
    sync = load_sync_module()
    target = tmp_path / "group" / "people.md"
    target.parent.mkdir(parents=True)
    previous_target = b"previous-target\n"
    target.write_bytes(previous_target)
    state_source = tmp_path / "state-source"
    previous_state = b'{"sha256":"private-state"}\n'
    state_source.write_bytes(previous_state)
    state = target.with_name(".people-doc-sync-state.json")
    state.symlink_to(state_source)
    monkeypatch.setattr(sync, "TARGET", target)
    monkeypatch.setattr(sync, "STATE", state)
    monkeypatch.setattr(sync, "BACKUP_DIR", target.parent / "backups")
    monkeypatch.setattr(sync, "fetch_markdown", lambda: ("## candidate-private-content\n", {}))

    with pytest.raises(SystemExit):
        sync.main()

    assert target.read_bytes() == previous_target
    assert state_source.read_bytes() == previous_state
    assert state.is_symlink()
    assert not (target.parent / "backups").exists()
    output = capsys.readouterr().out
    assert str(tmp_path) not in output
    assert "private-state" not in output
    assert "candidate-private-content" not in output


def test_systemd_user_units_run_wrapper_on_persistent_half_hour_schedule():
    service = SERVICE_PATH.read_text(encoding="utf-8")
    timer = TIMER_PATH.read_text(encoding="utf-8")

    assert "Wants=network-online.target" in service
    assert "After=network-online.target" in service
    assert "Type=oneshot" in service
    assert "UMask=0077" in service
    assert "TimeoutStartSec=90" in service
    assert "ExecStart=/usr/bin/bash %h/qq-hermes/scripts/sync_people_1079839771_from_qqdocs.sh" in service
    assert "restart" not in service.casefold()
    assert "Environment=" not in service
    assert "Cookie=" not in service
    assert "https://" not in service
    assert "OnCalendar=*-*-* *:00,30:00" in timer
    assert "Persistent=true" in timer
    assert "Unit=qq-hermes-people-sync.service" in timer
