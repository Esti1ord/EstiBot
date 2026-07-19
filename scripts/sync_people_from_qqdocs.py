#!/usr/bin/env python3
"""Sync QQ Docs markdown people document to local people.md when changed.

Reads the currently logged-in Firefox docs.qq.com cookies from the user's snap
Firefox profile, fetches the Tencent Docs markdown API, and updates a configured
QQ group people.md only when the remote content hash changes.

Designed for cron/no_agent usage: prints a short message only when it synced
or when an error occurs; stays silent when no update is needed.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shutil
import sqlite3
import stat
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))
from qq_hermes_bridge import config_utils  # noqa: E402

config_utils.load_dotenv(BASE_DIR / ".env")

DEFAULT_DOC_URL = "https://docs.qq.com/markdown/DV3ZkWmV3bFRidnhj?"
DEFAULT_TARGET = BASE_DIR / "groups" / str(config_utils.DEFAULT_TARGET_GROUP_ID) / "people.md"
API_URL = "https://docs.qq.com/api/markdown/read/data"


def file_id_from_doc_url(doc_url: str) -> str:
    match = re.search(r"/markdown/([^/?#]+)", doc_url or "")
    if not match:
        raise ValueError("QQ Docs markdown URL must contain /markdown/<doc_id>")
    token = match.group(1)
    encoded = token[1:] if token.startswith("D") else token
    padded = encoded + "=" * (-len(encoded) % 4)
    decoded = base64.b64decode(padded).decode("utf-8")
    if not decoded:
        raise ValueError("QQ Docs markdown URL has an empty decoded file id")
    return f"300000000${decoded}"


DOC_URL = os.getenv("QQ_DOCS_PEOPLE_DOC_URL", DEFAULT_DOC_URL).strip() or DEFAULT_DOC_URL
FILE_ID = os.getenv("QQ_DOCS_PEOPLE_FILE_ID", "").strip() or file_id_from_doc_url(DOC_URL)
FIREFOX_COOKIES = Path(os.getenv("QQ_DOCS_FIREFOX_COOKIES", str(Path.home() / "snap/firefox/common/.mozilla/firefox/oc6jt8qq.default/cookies.sqlite")))
TARGET = Path(os.getenv("QQ_DOCS_PEOPLE_TARGET", str(DEFAULT_TARGET)))
STATE = Path(os.getenv("QQ_DOCS_PEOPLE_STATE", str(TARGET.with_name(".people-doc-sync-state.json"))))
BACKUP_DIR = Path(os.getenv("QQ_DOCS_PEOPLE_BACKUP_DIR", str(TARGET.parent / "backups")))


def fail(msg: str, code: int = 1) -> None:
    print(f"people.md 自动同步失败：{msg}")
    raise SystemExit(code)


def load_cookie_header() -> str:
    if not FIREFOX_COOKIES.exists():
        fail("Firefox cookie 数据库不可用")
    try:
        with tempfile.TemporaryDirectory(prefix="qq-docs-people-sync-") as tmpdir:
            tmp_cookie = Path(tmpdir) / "cookies.sqlite"
            shutil.copy2(FIREFOX_COOKIES, tmp_cookie)
            os.chmod(tmp_cookie, 0o600)
            with sqlite3.connect(tmp_cookie) as con:
                rows = con.execute(
                    """
                    select host, name, value
                    from moz_cookies
                    where host like '%docs.qq.com%'
                       or host = '.qq.com'
                       or host like '%.qq.com'
                    """
                ).fetchall()
    except Exception:  # noqa: BLE001 - fixed content-safe scheduled-job failure
        fail("读取 Firefox cookie 失败")
    if not rows:
        fail("Firefox 中没有 docs.qq.com/qq.com 登录 cookie，请先用 Firefox 打开腾讯文档并登录")
    return "; ".join(f"{name}={value}" for _host, name, value in rows)


def fetch_markdown() -> tuple[str, dict]:
    cookie = load_cookie_header()
    body = json.dumps({"file_id": FILE_ID}).encode("utf-8")
    req = urllib.request.Request(
        API_URL,
        data=body,
        method="POST",
        headers={
            "User-Agent": "Mozilla/5.0",
            "Cookie": cookie,
            "Referer": DOC_URL,
            "X-Requested-With": "XMLHttpRequest",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception:  # noqa: BLE001 - fixed content-safe scheduled-job failure
        fail("请求腾讯文档失败")
    if type(payload) is not dict:
        fail("腾讯文档响应格式无效")
    if payload.get("retcode") != 0:
        fail("腾讯文档返回错误")
    result = payload.get("result")
    if type(result) is not dict:
        fail("腾讯文档响应格式无效")
    md = result.get("mark_down")
    if not isinstance(md, str) or not md.strip():
        fail("腾讯文档返回内容为空")
    meta = result.get("meta")
    return md, meta if type(meta) is dict else {}


def normalize(md: str) -> str:
    md = md.replace("\r\n", "\n").replace("\r", "\n").strip() + "\n"
    # bridge 优先识别“标签”，腾讯文档里如果写“关键词”则自动兼容。
    md = re.sub(r"(?m)^- 关键词[：:]", "- 标签：", md)
    return md


def _safe_existing_target(path: Path) -> bool:
    try:
        if not path.exists() and not path.is_symlink():
            return True
        metadata = path.lstat()
        return not path.is_symlink() and stat.S_ISREG(metadata.st_mode) and metadata.st_nlink == 1
    except OSError:
        return False


def snapshot_private_file(path: Path) -> bytes | None:
    if not isinstance(path, Path):
        raise TypeError("invalid snapshot path")
    if not path.exists() and not path.is_symlink():
        return None
    metadata = path.lstat()
    if path.is_symlink() or not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
        raise OSError("unsafe snapshot target")
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        opened = os.fstat(descriptor)
        if (
            not stat.S_ISREG(opened.st_mode)
            or opened.st_nlink != 1
            or opened.st_dev != metadata.st_dev
            or opened.st_ino != metadata.st_ino
        ):
            raise OSError("unsafe snapshot target")
        with os.fdopen(descriptor, "rb") as stream:
            descriptor = -1
            return stream.read()
    finally:
        if descriptor >= 0:
            os.close(descriptor)


def parse_state_snapshot(snapshot: bytes | None) -> dict:
    if snapshot is None:
        return {}
    try:
        value = json.loads(snapshot.decode("utf-8"))
        return value if type(value) is dict else {}
    except Exception:
        return {}


def _fsync_directory(path: Path) -> None:
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def atomic_write_private(path: Path, data: bytes) -> None:
    if not isinstance(path, Path) or type(data) is not bytes:
        raise TypeError("invalid atomic write input")
    parent = path.parent
    parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if parent.is_symlink() or not parent.is_dir() or not _safe_existing_target(path):
        raise OSError("unsafe atomic write target")
    descriptor = -1
    temporary: Path | None = None
    try:
        descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=parent)
        temporary = Path(temporary_name)
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            descriptor = -1
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if not _safe_existing_target(path):
            raise OSError("unsafe atomic write target")
        os.replace(temporary, path)
        temporary = None
        _fsync_directory(parent)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def save_state(state: dict) -> None:
    raw = (json.dumps(state, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    atomic_write_private(STATE, raw)


def _restore_snapshot(path: Path, snapshot: bytes | None) -> None:
    try:
        if snapshot is None:
            if path.exists() or path.is_symlink():
                if not _safe_existing_target(path):
                    return
                path.unlink()
                _fsync_directory(path.parent)
            return
        atomic_write_private(path, snapshot)
    except Exception:
        pass


def _remove_run_backup(path: Path | None) -> None:
    if path is None:
        return
    try:
        if path.exists() or path.is_symlink():
            if not _safe_existing_target(path):
                return
            path.unlink()
            _fsync_directory(path.parent)
    except Exception:
        pass


def main() -> None:
    md, _meta = fetch_markdown()
    md = normalize(md)
    digest = hashlib.sha256(md.encode("utf-8")).hexdigest()
    try:
        previous_target = snapshot_private_file(TARGET)
        previous_state = snapshot_private_file(STATE)
    except Exception:  # noqa: BLE001 - never expose local paths in scheduled logs
        fail("读取本地同步文件失败")
    old_state = parse_state_snapshot(previous_state)
    current_digest = hashlib.sha256(previous_target).hexdigest() if previous_target else ""

    if old_state.get("sha256") == digest and current_digest == digest:
        return

    run_backup: Path | None = None
    try:
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        BACKUP_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
        if BACKUP_DIR.is_symlink() or not BACKUP_DIR.is_dir():
            raise OSError("unsafe backup directory")
        BACKUP_DIR.chmod(0o700)
        backed_up = False
        if previous_target is not None and current_digest != digest:
            stamp = time.strftime("%Y%m%d-%H%M%S")
            nonce = os.urandom(6).hex()
            run_backup = BACKUP_DIR / f"people.md.{stamp}.{nonce}.autosync.bak"
            atomic_write_private(run_backup, previous_target)
            backed_up = True

        atomic_write_private(TARGET, md.encode("utf-8"))
        sections = len(re.findall(r"(?m)^##\s+", md))
        save_state(
            {
                "sha256": digest,
                "synced_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "chars": len(md),
                "sections": sections,
            }
        )
    except Exception:  # noqa: BLE001 - never expose paths or content in scheduled logs
        _restore_snapshot(TARGET, previous_target)
        _restore_snapshot(STATE, previous_state)
        _remove_run_backup(run_backup)
        fail("写入本地同步文件失败")
    print(f"people.md 已同步：sections={sections} chars={len(md)} backup={'created' if backed_up else 'none'}")


if __name__ == "__main__":
    main()
