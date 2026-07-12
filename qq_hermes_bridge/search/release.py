"""Privacy-safe versioned search release materialization and rollback drill."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tarfile
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Mapping


SCHEMA_VERSION = 1
SERVICE_NAME = "qq-hermes-bridge.service"
DROPIN_NAME = "90-search-release-drill.conf"
_CONFIG_KEYS = frozenset({
    "WEB_SEARCH_ORCHESTRATOR",
    "WEB_SEARCH_V2_CANARY_ENABLED",
    "WEB_SEARCH_V2_CANARY_GROUP_IDS",
})
_CONFIG_VALUES = {
    "WEB_SEARCH_ORCHESTRATOR": "v1",
    "WEB_SEARCH_V2_CANARY_ENABLED": "false",
    "WEB_SEARCH_V2_CANARY_GROUP_IDS": "",
}
_SAFE_ABSOLUTE_PATH = re.compile(r"/[A-Za-z0-9._/-]+")
_SAFE_FIELDS = frozenset({
    "status", "stage", "error", "schema_version", "tracked_files_only",
    "artifact_ready", "v1_healthy", "v2_healthy", "canary_disabled",
    "role_count", "credential_count", "duplicate_count", "restart_count",
})


@dataclass(frozen=True, repr=False)
class ReleaseManifest:
    schema_version: int
    release_id: str
    revision: str
    artifact_kind: str
    tracked_files_only: bool
    config_contract: str


class ReleaseError(RuntimeError):
    """Fixed, content-free operational failure."""


def _fail(reason: str) -> None:
    raise ReleaseError(reason if reason in {
        "invalid_manifest", "invalid_revision", "invalid_contract",
        "artifact_failed", "service_failed", "restore_failed",
    } else "internal")


def _has_symlink_component(path: Path) -> bool:
    candidate = path if path.is_absolute() else path.absolute()
    for parent in (candidate, *candidate.parents):
        try:
            if parent.is_symlink():
                return True
        except OSError:
            return True
    return False


def load_manifest(path: Path, *, base_dir: Path) -> ReleaseManifest:
    if path.is_symlink() or not path.is_file():
        _fail("invalid_manifest")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        _fail("invalid_manifest")
    if type(raw) is not dict or set(raw) != {
        "schema_version", "release_id", "revision", "artifact_kind",
        "tracked_files_only", "config_contract",
    }:
        _fail("invalid_manifest")
    revision = raw.get("revision")
    release_id = raw.get("release_id")
    contract = raw.get("config_contract")
    if not (
        raw.get("schema_version") == SCHEMA_VERSION
        and raw.get("artifact_kind") == "git_archive"
        and raw.get("tracked_files_only") is True
        and type(revision) is str and len(revision) == 40
        and all(char in "0123456789abcdef" for char in revision)
        and type(release_id) is str and 1 <= len(release_id) <= 80
        and all(char.isalnum() or char in "-_" for char in release_id)
        and type(contract) is str
    ):
        _fail("invalid_manifest")
    contract_path = (base_dir / contract).resolve()
    release_root = (base_dir / "deploy" / "search-release").resolve()
    try:
        contract_path.relative_to(release_root)
    except ValueError:
        _fail("invalid_contract")
    if (
        contract_path.suffix != ".env" or not contract_path.is_file()
        or contract_path.is_symlink()
    ):
        _fail("invalid_contract")
    validate_config_contract(contract_path)
    return ReleaseManifest(
        SCHEMA_VERSION, release_id, revision, "git_archive", True, contract,
    )


def validate_config_contract(path: Path) -> None:
    seen: set[str] = set()
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        _fail("invalid_contract")
    if len(lines) > 100:
        _fail("invalid_contract")
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            _fail("invalid_contract")
        key, value = line.split("=", 1)
        if key not in _CONFIG_KEYS or key in seen or value != _CONFIG_VALUES.get(key):
            _fail("invalid_contract")
        seen.add(key)
    if seen != _CONFIG_KEYS:
        _fail("invalid_contract")


def resolve_revision(manifest: ReleaseManifest, *, base_dir: Path) -> str:
    result = subprocess.run(
        ["git", "rev-parse", "--verify", f"{manifest.revision}^{{commit}}"],
        cwd=base_dir, stdin=subprocess.DEVNULL, capture_output=True, text=True,
        timeout=5.0, check=False,
    )
    resolved = result.stdout.strip()
    if result.returncode != 0 or resolved != manifest.revision:
        _fail("invalid_revision")
    return resolved


def _safe_archive_member(member: tarfile.TarInfo) -> bool:
    path = PurePosixPath(member.name)
    return bool(
        member.name and not path.is_absolute() and ".." not in path.parts
        and not member.issym() and not member.islnk()
        and (member.isdir() or member.isfile())
    )


def _tree_digest(path: Path) -> str | None:
    """Return a private deterministic digest for an all-regular extracted tree."""
    digest = hashlib.sha256()
    try:
        if path.is_symlink() or not path.is_dir():
            return None
        for candidate in sorted(path.rglob("*"), key=lambda item: item.as_posix()):
            relative = candidate.relative_to(path).as_posix().encode("utf-8")
            if candidate.is_symlink():
                return None
            if candidate.is_dir():
                digest.update(b"D\0" + relative + b"\0")
                continue
            if not candidate.is_file():
                return None
            digest.update(b"F\0" + relative + b"\0")
            with candidate.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(chunk)
    except (OSError, ValueError):
        return None
    return digest.hexdigest()


def materialize_artifact(
    manifest: ReleaseManifest,
    *,
    base_dir: Path,
    release_root: Path,
) -> Path:
    resolve_revision(manifest, base_dir=base_dir)
    if _has_symlink_component(release_root):
        _fail("artifact_failed")
    release_root.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(release_root, 0o700)
    release_root = release_root.resolve()
    target = release_root / f"{manifest.release_id}-{manifest.revision}"
    temporary: Path | None = Path(tempfile.mkdtemp(prefix="release-", dir=release_root))
    archive = temporary.with_suffix(".tar")
    try:
        result = subprocess.run(
            ["git", "archive", "--format=tar", f"--output={archive}", manifest.revision],
            cwd=base_dir, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=30.0, check=False,
        )
        if result.returncode != 0:
            _fail("artifact_failed")
        with tarfile.open(archive, "r:") as bundle:
            members = bundle.getmembers()
            if not members or any(not _safe_archive_member(item) for item in members):
                _fail("artifact_failed")
            bundle.extractall(temporary, members=members, filter="data")
        os.chmod(temporary, 0o700)
        if target.exists():
            if target.is_symlink() or _tree_digest(target) != _tree_digest(temporary):
                _fail("artifact_failed")
            shutil.rmtree(temporary)
            temporary = None
            return target
        temporary.replace(target)
        temporary = None
        return target
    except ReleaseError:
        raise
    except BaseException:
        _fail("artifact_failed")
    finally:
        try:
            archive.unlink(missing_ok=True)
        except OSError:
            pass
        if temporary is not None and temporary.exists():
            shutil.rmtree(temporary, ignore_errors=True)


def artifact_is_tracked_only(path: Path) -> bool:
    forbidden = {".env", "logs", "groups", "napcat-data", "__pycache__", ".git"}
    try:
        if path.is_symlink() or not path.is_dir():
            return False
        for candidate in path.rglob("*"):
            relative = candidate.relative_to(path)
            if any(part in forbidden or part.endswith(".pyc") for part in relative.parts):
                return False
            if candidate.is_symlink():
                return False
            if not candidate.is_dir() and not candidate.is_file():
                return False
    except OSError:
        return False
    return (path / "bridge.py").is_file() and (path / "start-bridge.sh").is_file()


def _run(command: list[str], *, timeout: float = 20.0) -> bool:
    try:
        return subprocess.run(
            command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=timeout, check=False,
        ).returncode == 0
    except BaseException:
        return False


def _service_state(expected_mode: str, *, timeout: float = 20.0) -> Mapping[str, object]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            import httpx
            active = _run(["systemctl", "--user", "is-active", "--quiet", SERVICE_NAME], timeout=2.0)
            health = httpx.get("http://127.0.0.1:18765/health", timeout=2.0, trust_env=False)
            admin = httpx.get("http://127.0.0.1:18765/admin/state", timeout=2.0, trust_env=False)
            raw = admin.json() if admin.status_code == 200 else {}
            web = raw.get("web_search") if type(raw) is dict else {}
            web = web if type(web) is dict else {}
            roles = sum(
                type(web.get(role)) is dict and web[role].get("ready") is True
                for role in ("primary", "assist", "fallback")
            )
            selector_absent_or_disabled = (
                web.get("v2_canary_enabled") is False
                if expected_mode == "v1"
                else "v2_canary_enabled" not in web
            )
            if (
                active and health.status_code == 200 and health.json() == {"ok": True}
                and web.get("orchestrator_mode") == expected_mode
                and selector_absent_or_disabled and roles == 3
            ):
                return {"healthy": True, "canary_disabled": True, "role_count": roles}
        except BaseException:
            pass
        time.sleep(0.2)
    return {"healthy": False, "canary_disabled": False, "role_count": 0}


def _write_dropin(*, artifact: Path, contract: Path, base_dir: Path) -> Path:
    directory = Path.home() / ".config" / "systemd" / "user" / f"{SERVICE_NAME}.d"
    if _has_symlink_component(directory):
        _fail("service_failed")
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(directory, 0o700)
    target = directory / DROPIN_NAME
    runner = (base_dir / "scripts" / "search-release-service.sh").resolve()
    for candidate in (artifact, contract, runner):
        rendered = str(candidate)
        if not candidate.is_absolute() or len(rendered) > 1000 or not _SAFE_ABSOLUTE_PATH.fullmatch(rendered):
            _fail("service_failed")
    if target.exists():
        _fail("service_failed")
    content = (
        "[Service]\n"
        f"WorkingDirectory={artifact}\n"
        "ExecStart=\n"
        f"ExecStart={runner} {artifact} {contract}\n"
    )
    temporary = target.with_suffix(".tmp")
    try:
        temporary.unlink(missing_ok=True)
        temporary.write_text(content, encoding="utf-8")
        os.chmod(temporary, stat.S_IRUSR | stat.S_IWUSR)
        os.link(temporary, target)
        temporary.unlink()
    except OSError:
        temporary.unlink(missing_ok=True)
        _fail("service_failed")
    return target


def drill(*, base_dir: Path, release_root: Path) -> dict[str, object]:
    manifest_path = base_dir / "deploy" / "search-release" / "previous-v1.json"
    manifest = load_manifest(manifest_path, base_dir=base_dir)
    artifact = materialize_artifact(manifest, base_dir=base_dir, release_root=release_root)
    if not artifact_is_tracked_only(artifact):
        _fail("artifact_failed")
    contract = (base_dir / manifest.config_contract).resolve()
    runtime_copy: Path | None = None
    dropin: Path | None = None
    v1_state: Mapping[str, object] = {}
    restored: Mapping[str, object] = {}
    failure: ReleaseError | None = None
    try:
        runtime_copy = Path(tempfile.mkdtemp(prefix="runtime-", dir=release_root))
        runtime_copy.rmdir()
        shutil.copytree(artifact, runtime_copy, symlinks=False)
        dropin = _write_dropin(artifact=runtime_copy, contract=contract, base_dir=base_dir)
        if not _run(["systemctl", "--user", "daemon-reload"]):
            _fail("service_failed")
        if not _run(["systemctl", "--user", "restart", SERVICE_NAME]):
            _fail("service_failed")
        v1_state = _service_state("v1")
        if v1_state.get("healthy") is not True:
            _fail("service_failed")
    except ReleaseError as exc:
        failure = exc
    finally:
        if dropin is not None:
            try:
                dropin.unlink(missing_ok=True)
                if dropin.parent.exists() and not any(dropin.parent.iterdir()):
                    dropin.parent.rmdir()
            except OSError:
                pass
        reloaded = _run(["systemctl", "--user", "daemon-reload"])
        restarted = reloaded and _run(["systemctl", "--user", "restart", SERVICE_NAME])
        restored = _service_state("v2") if restarted else {}
        if restored.get("healthy") is True and runtime_copy is not None:
            shutil.rmtree(runtime_copy, ignore_errors=True)
    if restored.get("healthy") is not True:
        _fail("restore_failed")
    if failure is not None:
        raise failure
    return {
        "status": "pass", "stage": "artifact_rollback", "error": "none",
        "schema_version": SCHEMA_VERSION, "tracked_files_only": True,
        "artifact_ready": True, "v1_healthy": v1_state.get("healthy") is True,
        "v2_healthy": restored.get("healthy") is True,
        "canary_disabled": restored.get("canary_disabled") is True,
        "role_count": restored.get("role_count", 0), "restart_count": 2,
    }


def safe_result(value: Mapping[str, object]) -> dict[str, object]:
    return {key: value[key] for key in _SAFE_FIELDS if key in value}


def main(argv: list[str] | None = None, *, base_dir: Path | None = None) -> int:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("command", choices=("verify", "materialize", "drill"))
    parser.add_argument("--release-root", type=Path)
    args = parser.parse_args(argv)
    root = (base_dir or Path(__file__).resolve().parents[2]).resolve()
    releases = (args.release_root or (Path.home() / ".local" / "state" / "qq-hermes" / "releases")).resolve()
    try:
        manifest = load_manifest(root / "deploy" / "search-release" / "previous-v1.json", base_dir=root)
        if args.command == "verify":
            resolve_revision(manifest, base_dir=root)
            result = {"status": "pass", "stage": "verify", "error": "none", "schema_version": SCHEMA_VERSION, "tracked_files_only": True}
        elif args.command == "materialize":
            artifact = materialize_artifact(manifest, base_dir=root, release_root=releases)
            passed = artifact_is_tracked_only(artifact)
            result = {"status": "pass" if passed else "fail", "stage": "materialize", "error": "none" if passed else "artifact_failed", "schema_version": SCHEMA_VERSION, "tracked_files_only": passed, "artifact_ready": passed}
        else:
            result = drill(base_dir=root, release_root=releases)
    except ReleaseError as exc:
        result = {"status": "fail", "stage": args.command, "error": str(exc), "schema_version": SCHEMA_VERSION}
    print(json.dumps(safe_result(result), sort_keys=True))
    return 0 if result.get("status") == "pass" else 1


__all__ = [
    "ReleaseError", "ReleaseManifest", "artifact_is_tracked_only", "drill",
    "load_manifest", "main", "materialize_artifact", "resolve_revision",
    "safe_result", "validate_config_contract",
]
