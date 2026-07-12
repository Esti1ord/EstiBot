from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from qq_hermes_bridge.search import release


ROOT = Path(__file__).resolve().parents[1]


def test_versioned_manifest_resolves_to_immutable_tracked_revision():
    manifest = release.load_manifest(
        ROOT / "deploy" / "search-release" / "previous-v1.json", base_dir=ROOT,
    )
    assert release.resolve_revision(manifest, base_dir=ROOT) == manifest.revision
    assert manifest.tracked_files_only is True
    assert subprocess.run(
        ["git", "check-ignore", "--quiet", manifest.config_contract],
        cwd=ROOT, capture_output=True, check=False,
    ).returncode != 0


def test_materialized_artifact_excludes_local_and_sensitive_paths(tmp_path):
    manifest = release.load_manifest(
        ROOT / "deploy" / "search-release" / "previous-v1.json", base_dir=ROOT,
    )
    artifact = release.materialize_artifact(manifest, base_dir=ROOT, release_root=tmp_path)
    assert release.artifact_is_tracked_only(artifact)
    assert not (artifact / ".env").exists()
    assert not (artifact / ".git").exists()
    assert not (artifact / "logs").exists()
    assert not (artifact / "groups").exists()
    assert not tuple(artifact.rglob("*.pyc"))


def test_config_contract_rejects_non_allowlisted_or_duplicate_fields(tmp_path):
    invalid = tmp_path / "rollback.env"
    invalid.write_text("WEB_SEARCH_ORCHESTRATOR=v1\nUNSAFE_FIELD=value\n", encoding="utf-8")
    with pytest.raises(release.ReleaseError, match="invalid_contract"):
        release.validate_config_contract(invalid)


@pytest.mark.parametrize("line", (
    "WEB_SEARCH_ORCHESTRATOR=v2",
    "WEB_SEARCH_V2_CANARY_ENABLED=true",
    "WEB_SEARCH_V2_CANARY_GROUP_IDS=123",
))
def test_config_contract_rejects_non_rollback_values(tmp_path, line):
    values = {
        "WEB_SEARCH_ORCHESTRATOR": "v1",
        "WEB_SEARCH_V2_CANARY_ENABLED": "false",
        "WEB_SEARCH_V2_CANARY_GROUP_IDS": "",
    }
    key = line.split("=", 1)[0]
    values[key] = line.split("=", 1)[1]
    contract = tmp_path / "rollback.env"
    contract.write_text("".join(f"{name}={value}\n" for name, value in values.items()), encoding="utf-8")
    with pytest.raises(release.ReleaseError, match="invalid_contract"):
        release.validate_config_contract(contract)


def test_config_contract_rejects_ignored_tail(tmp_path):
    contract = tmp_path / "rollback.env"
    contract.write_text(
        "WEB_SEARCH_ORCHESTRATOR=v1\n"
        "WEB_SEARCH_V2_CANARY_ENABLED=false\n"
        "WEB_SEARCH_V2_CANARY_GROUP_IDS=\n"
        + "# bounded\n" * 98,
        encoding="utf-8",
    )
    with pytest.raises(release.ReleaseError, match="invalid_contract"):
        release.validate_config_contract(contract)


def test_safe_result_discards_paths_revision_and_arbitrary_content():
    result = release.safe_result({
        "status": "pass", "stage": "verify", "error": "none",
        "artifact_ready": True, "path": "/private", "revision": "secret",
        "body": "content", "identifier": 123,
    })
    assert result == {
        "status": "pass", "stage": "verify", "error": "none",
        "artifact_ready": True,
    }
    rendered = json.dumps(result)
    assert "/private" not in rendered
    assert "content" not in rendered


def test_dropin_rejects_injectable_or_existing_runtime_paths(monkeypatch, tmp_path):
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    base = tmp_path / "base"
    runner = base / "scripts" / "search-release-service.sh"
    runner.parent.mkdir(parents=True)
    runner.write_text("", encoding="utf-8")
    contract = base / "deploy" / "search-release" / "v1.env"
    contract.parent.mkdir(parents=True)
    contract.write_text("", encoding="utf-8")
    artifact = tmp_path / "bad path"
    artifact.mkdir()
    with pytest.raises(release.ReleaseError, match="service_failed"):
        release._write_dropin(artifact=artifact, contract=contract, base_dir=base)


def test_materialize_rejects_symlink_release_root(tmp_path):
    manifest = release.load_manifest(
        ROOT / "deploy" / "search-release" / "previous-v1.json", base_dir=ROOT,
    )
    real = tmp_path / "real"
    real.mkdir()
    linked = tmp_path / "linked"
    linked.symlink_to(real, target_is_directory=True)
    with pytest.raises(release.ReleaseError, match="artifact_failed"):
        release.materialize_artifact(manifest, base_dir=ROOT, release_root=linked)


def test_drill_restores_v2_even_when_previous_service_fails(monkeypatch, tmp_path):
    manifest = release.ReleaseManifest(1, "old", "a" * 40, "git_archive", True, "deploy/search-release/v1-rollback.env")
    artifact = tmp_path / "old"
    artifact.mkdir()
    dropin = tmp_path / "dropin.conf"
    monkeypatch.setattr(release, "load_manifest", lambda *_args, **_kwargs: manifest)
    monkeypatch.setattr(release, "materialize_artifact", lambda *_args, **_kwargs: artifact)
    monkeypatch.setattr(release, "artifact_is_tracked_only", lambda *_args, **_kwargs: True)
    monkeypatch.setattr(release.shutil, "copytree", lambda _source, target, **_kwargs: target.mkdir())
    monkeypatch.setattr(release, "_write_dropin", lambda **_kwargs: dropin)
    dropin.write_text("x", encoding="utf-8")
    monkeypatch.setattr(release, "_run", lambda *_args, **_kwargs: True)
    states = iter(({"healthy": False}, {"healthy": True, "canary_disabled": True, "role_count": 3}))
    monkeypatch.setattr(release, "_service_state", lambda *_args, **_kwargs: next(states))
    with pytest.raises(release.ReleaseError, match="service_failed"):
        release.drill(base_dir=ROOT, release_root=tmp_path)
    assert not dropin.exists()
    assert not tuple(tmp_path.glob("runtime-*"))


def test_successful_drill_keeps_source_artifact_immutable_and_removes_runtime_copy(monkeypatch, tmp_path):
    manifest = release.ReleaseManifest(1, "old", "a" * 40, "git_archive", True, "deploy/search-release/v1-rollback.env")
    artifact = tmp_path / "old"
    artifact.mkdir()
    marker = artifact / "bridge.py"
    marker.write_text("tracked", encoding="utf-8")
    (artifact / "start-bridge.sh").write_text("tracked", encoding="utf-8")
    dropin = tmp_path / "dropin.conf"
    runtime_paths = []
    monkeypatch.setattr(release, "load_manifest", lambda *_args, **_kwargs: manifest)
    monkeypatch.setattr(release, "materialize_artifact", lambda *_args, **_kwargs: artifact)
    monkeypatch.setattr(release, "artifact_is_tracked_only", lambda *_args, **_kwargs: True)

    def write_dropin(**kwargs):
        runtime_paths.append(kwargs["artifact"])
        dropin.write_text("x", encoding="utf-8")
        return dropin

    monkeypatch.setattr(release, "_write_dropin", write_dropin)
    monkeypatch.setattr(release, "_run", lambda *_args, **_kwargs: True)
    states = iter((
        {"healthy": True, "canary_disabled": True, "role_count": 3},
        {"healthy": True, "canary_disabled": True, "role_count": 3},
    ))
    monkeypatch.setattr(release, "_service_state", lambda *_args, **_kwargs: next(states))
    result = release.drill(base_dir=ROOT, release_root=tmp_path)
    assert result["status"] == "pass"
    assert marker.read_text(encoding="utf-8") == "tracked"
    assert runtime_paths and not runtime_paths[0].exists()
    assert not tuple(tmp_path.glob("runtime-*"))


def test_operational_scripts_have_no_model_onebot_or_qq_send_dependency():
    sources = "\n".join(
        (ROOT / path).read_text(encoding="utf-8")
        for path in (
            "qq_hermes_bridge/search/release.py",
            "scripts/search-release.py",
            "scripts/search-release-service.sh",
        )
    ).casefold()
    for forbidden in ("generate_text", "onebot", "send_group", "send_msg"):
        assert forbidden not in sources
