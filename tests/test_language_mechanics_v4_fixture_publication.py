from __future__ import annotations

import ast
import hashlib
import importlib
import os
from pathlib import Path
import re
import stat
import subprocess

import pytest

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v4_fixture as fixture
from qq_hermes_bridge import language_mechanics_v4_fixture_publication as publication


INVENTED_SOURCE = "1" * 40


def _root(tmp_path: Path) -> Path:
    root = tmp_path.resolve()
    (root / "tests" / "fixtures").mkdir(parents=True)
    return root


def _paths(root: Path) -> dict[str, Path]:
    return {
        role: root / relative
        for role, relative in publication.TARGET_RELATIVE_PATHS.items()
    }


def _fast_artifacts() -> dict[str, bytes]:
    return {
        role: canonical.canonical_bytes({"invented_role": role})
        for role in ("manifest", "development", "selection", "final")
    }


def _install_fast_bundle(monkeypatch: pytest.MonkeyPatch) -> None:
    artifacts = _fast_artifacts()
    monkeypatch.setattr(publication.fixture, "render_artifacts", lambda **_kwargs: artifacts)
    monkeypatch.setattr(publication.fixture, "validate_artifact_bundle", lambda value: value)


def _artifact_bytes(paths: dict[str, Path]) -> dict[str, bytes]:
    return {role: paths[role].read_bytes() for role in publication._ARTIFACT_ROLES}


def _git(root: Path, *arguments: str) -> str:
    return subprocess.run(
        ("git", *arguments),
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _resign_receipt(events: list[dict[str, object]]) -> bytes:
    previous = "0" * 64
    lines: list[bytes] = []
    for sequence, event in enumerate(events):
        unsigned = canonical.unsigned_payload(event)
        unsigned["sequence"] = sequence
        unsigned["previous_line_sha256"] = previous
        line = canonical.canonical_bytes(canonical.signed_payload(publication.RECEIPT_DOMAIN, unsigned))
        lines.append(line)
        previous = hashlib.sha256(line).hexdigest()
    return b"".join(lines)


def _synthetic_frozen_repository(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[Path, str]:
    root = tmp_path / "repository"
    root.mkdir(parents=True)
    _git(root, "init", "-q")
    _git(root, "config", "user.name", "Fixture Test")
    _git(root, "config", "user.email", "fixture@example.invalid")

    anchor_path = (
        ".trellis/tasks/07-20-language-mechanics-v3/research/"
        "phase-17f6c-v4-fixture-publisher-implementation-anchor.md"
    )
    preflight_path = (
        ".trellis/tasks/07-20-language-mechanics-v3/research/"
        "phase-17f7-v4-fixture-publication-preflight.md"
    )
    source_path = "qq_hermes_bridge/language_mechanics_v4_fixture_publication.py"
    test_path = "tests/test_language_mechanics_v4_fixture_publication.py"
    fixture_path = "qq_hermes_bridge/language_mechanics_v4_fixture.py"
    for relative in publication.RELATED_SOURCE_PATHS:
        if relative in {anchor_path, preflight_path}:
            continue
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"invented research record\n")

    implementation_source = Path(publication.__file__).read_bytes()
    for name in (
        "PUBLISHER_IMPLEMENTATION_COMMIT",
        "PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB",
        "PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB",
        "PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT",
    ):
        implementation_source, count = re.subn(
            rb"(?m)^" + name.encode("ascii") + rb" = .+$",
            name.encode("ascii") + b' = "0" * 40',
            implementation_source,
        )
        assert count == 1
    (root / source_path).write_bytes(implementation_source)
    (root / test_path).write_bytes(b"invented publisher tests\n")
    (root / fixture_path).write_bytes(b"invented frozen fixture owner\n")
    _git(
        root,
        "add",
        "--",
        *[path for path in publication.RELATED_SOURCE_PATHS if path not in {anchor_path, preflight_path}],
    )
    _git(root, "commit", "-q", "-m", "publisher implementation")
    implementation_commit = _git(root, "rev-parse", "HEAD")
    implementation_blob = _git(root, "rev-parse", f"{implementation_commit}:{source_path}")
    test_blob = _git(root, "rev-parse", f"{implementation_commit}:{test_path}")
    fixture_blob = _git(root, "rev-parse", f"{implementation_commit}:{fixture_path}")

    anchor = root / anchor_path
    anchor.parent.mkdir(parents=True, exist_ok=True)
    anchor.write_bytes(b"invented publisher anchor\n")
    _git(root, "add", "--", anchor_path)
    _git(root, "commit", "-q", "-m", "publisher anchor")
    anchor_commit = _git(root, "rev-parse", "HEAD")

    frozen_source = implementation_source
    values = {
        "PUBLISHER_IMPLEMENTATION_COMMIT": implementation_commit,
        "PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB": implementation_blob,
        "PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB": test_blob,
        "PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT": anchor_commit,
    }
    for name, value in values.items():
        frozen_source = frozen_source.replace(
            name.encode("ascii") + b' = "0" * 40',
            name.encode("ascii") + f' = "{value}"'.encode("ascii"),
            1,
        )
        monkeypatch.setattr(publication, name, value)
    (root / source_path).write_bytes(frozen_source)
    _git(root, "add", "--", source_path)
    _git(root, "commit", "-q", "-m", "publisher source freeze")
    source_freeze_commit = _git(root, "rev-parse", "HEAD")
    preflight = root / preflight_path
    preflight.parent.mkdir(parents=True, exist_ok=True)
    preflight.write_bytes(b"invented fixed publication preflight\n")
    _git(root, "add", "--", preflight_path)
    _git(root, "commit", "-q", "-m", "publication preflight")
    source_commit = _git(root, "rev-parse", "HEAD")
    assert _git(root, "log", "-1", "--format=%H", source_commit, "--", source_path) == source_freeze_commit
    monkeypatch.setattr(publication, "FIXTURE_SOURCE_FREEZE_COMMIT", implementation_commit)
    monkeypatch.setattr(publication, "FIXTURE_SOURCE_FREEZE_GIT_BLOB", fixture_blob)
    assert publication._publisher_identity_state() == "publisher_implementation_frozen"
    return root.resolve(), source_commit


def test_protocol_constants_error_order_and_frozen_owner_binding() -> None:
    assert publication.FIXTURE_SOURCE_FREEZE_COMMIT == "04c1ba05279816104f626438de072675e5c0d13a"
    assert publication.FIXTURE_SOURCE_FREEZE_GIT_BLOB == "66dfbb4ecb3dec5aebd6e856ffb8593577d358a6"
    assert publication.ERROR_CODE_ORDER == (
        "fixture_v4_publication:cli",
        "fixture_v4_publication:source",
        "fixture_v4_publication:index",
        "fixture_v4_publication:output",
        "fixture_v4_publication:receipt",
        "fixture_v4_publication:render",
        "fixture_v4_publication:write",
        "fixture_v4_publication:readback",
        "fixture_v4_publication:result",
        "fixture_v4_publication:failure",
    )
    assert publication.EVENT_ORDER == (
        "attempt_started",
        "manifest_intent",
        "manifest_published",
        "development_intent",
        "development_published",
        "selection_intent",
        "selection_published",
        "final_intent",
        "final_published",
        "result_intent",
        "result_committed",
    )
    upstream = publication._require_frozen_fixture_owner()
    assert upstream.implementation_identity_state == "implementation_frozen"
    assert upstream.fixture_implementation_commit == fixture.FIXTURE_IMPLEMENTATION_COMMIT
    assert upstream.fixture_implementation_owner_blob == fixture.FIXTURE_IMPLEMENTATION_OWNER_GIT_BLOB
    assert upstream.fixture_implementation_test_blob == fixture.FIXTURE_IMPLEMENTATION_TEST_GIT_BLOB
    assert upstream.fixture_implementation_anchor_commit == fixture.FIXTURE_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
    assert upstream.fixed_publication_authorized is False


def test_publisher_identity_lifecycle_is_freeze_compatible_and_authorization_claim_false(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert publication._publisher_identity_state() in {
        "publisher_implementation_pending",
        "publisher_implementation_frozen",
    }
    assert publication.FIXED_PUBLICATION_AUTHORIZED is False

    for name in (
        "PUBLISHER_IMPLEMENTATION_COMMIT",
        "PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB",
        "PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB",
        "PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT",
    ):
        monkeypatch.setattr(publication, name, "0" * 40)
    assert publication._publisher_identity_state() == "publisher_implementation_pending"

    values = ("2" * 40, "3" * 40, "4" * 40, "5" * 40)
    for name, value in zip(
        (
            "PUBLISHER_IMPLEMENTATION_COMMIT",
            "PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB",
            "PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB",
            "PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT",
        ),
        values,
    ):
        monkeypatch.setattr(publication, name, value)
    assert publication._publisher_identity_state() == "publisher_implementation_frozen"

    verifier_calls: list[tuple[Path, str]] = []

    def verifier(root: Path, source_commit: str) -> None:
        verifier_calls.append((root, source_commit))
        raise publication._fail("fixture_v4_publication:index")

    monkeypatch.setattr(publication, "_verify_repository_source", verifier)
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as reachable:
        publication._publish_to_root(
            Path("/invented-repository"),
            "6" * 40,
            authorization=publication._FIXED_AUTHORIZATION,
        )
    assert reachable.value.code == "fixture_v4_publication:index"
    assert verifier_calls == [(Path("/invented-repository"), "6" * 40)]

    monkeypatch.setattr(publication, "PUBLISHER_IMPLEMENTATION_COMMIT", "0" * 40)
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as captured:
        publication._publisher_identity_state()
    assert captured.value.code == "fixture_v4_publication:source"
    monkeypatch.setattr(publication, "PUBLISHER_IMPLEMENTATION_COMMIT", "2" * 40)
    monkeypatch.setattr(publication, "FIXED_PUBLICATION_AUTHORIZED", True)
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as authorization:
        publication._publisher_identity_state()
    assert authorization.value.code == "fixture_v4_publication:source"


def test_import_default_help_and_invalid_cli_are_inert(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    calls: list[str] = []

    def forbidden(source_commit: str) -> dict[str, object]:
        calls.append(source_commit)
        raise AssertionError

    monkeypatch.setattr(publication, "_run_fixed_publication", forbidden)
    assert importlib.reload(publication) is publication
    monkeypatch.setattr(publication, "_run_fixed_publication", forbidden)
    assert publication.main([]) == 0
    assert publication.main(["--help"]) == 0
    assert publication.main(["--publish"]) == 2
    assert publication.main(["--source-commit", INVENTED_SOURCE, "--publish"]) == 2
    assert publication.main(["--publish", "--source-commit", INVENTED_SOURCE, "--force"]) == 2
    assert calls == []
    output = capsys.readouterr().out
    assert "usage:" in output
    assert "fixture_v4_publication:cli" in output


def test_valid_fixed_cli_shape_refuses_before_render_or_target_probe(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def forbidden_render(**_kwargs: object) -> dict[str, bytes]:
        calls.append("render")
        raise AssertionError

    monkeypatch.setattr(publication.fixture, "render_artifacts", forbidden_render)
    assert publication.main(["--publish", "--source-commit", INVENTED_SOURCE]) == 2
    assert calls == []


def test_temporary_invented_publication_has_exact_receipt_order_and_no_replace(tmp_path: Path) -> None:
    root = _root(tmp_path)
    result = publication._publish_invented(root)
    paths = _paths(root)

    assert result["status"] == "fixture_publication_passed"
    assert result["receipt_events"] == list(publication.EVENT_ORDER)
    assert not paths["failure"].exists()
    for role in (*publication._ARTIFACT_ROLES, "receipt", "result"):
        metadata = paths[role].lstat()
        assert stat.S_ISREG(metadata.st_mode)
        assert not stat.S_ISLNK(metadata.st_mode)
        assert stat.S_IMODE(metadata.st_mode) == 0o644
        assert metadata.st_nlink == 1

    receipt_data = paths["receipt"].read_bytes()
    events = publication.validate_receipt_bytes(receipt_data, expected_source_commit=INVENTED_SOURCE)
    assert tuple(event["event"] for event in events) == publication.EVENT_ORDER
    for index, line in enumerate(receipt_data.splitlines(keepends=True)):
        expected_previous = "0" * 64 if index == 0 else hashlib.sha256(receipt_data.splitlines(keepends=True)[index - 1]).hexdigest()
        assert events[index]["previous_line_sha256"] == expected_previous

    result_payload = publication.validate_result_bytes(
        paths["result"].read_bytes(),
        expected_source_commit=INVENTED_SOURCE,
        receipt_bytes=receipt_data,
        artifact_bytes=_artifact_bytes(paths),
    )
    assert result_payload["receipt_prefix"]["events"] == 10
    for role in publication._ARTIFACT_ROLES:
        data = paths[role].read_bytes()
        assert result_payload["artifact_identities"][role] == publication._identity(data)

    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as captured:
        publication._publish_invented(root)
    assert captured.value.code == "fixture_v4_publication:output"


@pytest.mark.parametrize(
    ("fault", "expected_events", "expected_stage", "published_roles"),
    (
        (publication._FaultPlan("render"), 1, "fixture_v4_publication:render", ()),
        (publication._FaultPlan("write", "manifest"), 2, "fixture_v4_publication:write", ()),
        (publication._FaultPlan("readback", "manifest"), 2, "fixture_v4_publication:readback", ("manifest",)),
        (publication._FaultPlan("result"), 10, "fixture_v4_publication:result", publication._ARTIFACT_ROLES),
    ),
)
def test_post_receipt_failures_are_content_free_and_never_retry(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fault: publication._FaultPlan,
    expected_events: int,
    expected_stage: str,
    published_roles: tuple[str, ...],
) -> None:
    root = _root(tmp_path)
    _install_fast_bundle(monkeypatch)
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as captured:
        publication._publish_invented(root, fault=fault)
    assert captured.value.code == expected_stage

    paths = _paths(root)
    receipt_data = paths["receipt"].read_bytes()
    events = publication.validate_receipt_bytes(receipt_data, expected_source_commit=INVENTED_SOURCE)
    assert len(events) == expected_events
    failure = publication.validate_failure_bytes(
        paths["failure"].read_bytes(),
        expected_source_commit=INVENTED_SOURCE,
        receipt_bytes=receipt_data,
    )
    assert failure["stage"] == expected_stage
    assert failure["receipt_prefix"]["events"] == expected_events
    assert not paths["result"].exists()
    for role in publication._ARTIFACT_ROLES:
        assert paths[role].exists() is (role in published_roles)
    assert set(failure) == {
        "schema",
        "schema_version",
        "status",
        "source_commit",
        "stage",
        "receipt_prefix",
        "zero_counts",
        "false_claims",
        canonical.SIGNATURE_FIELD,
    }


def test_failure_publication_failure_is_terminal_and_content_free(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = _root(tmp_path)
    _install_fast_bundle(monkeypatch)
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as captured:
        publication._publish_invented(root, fault=publication._FaultPlan("failure"))
    assert captured.value.code == "fixture_v4_publication:failure"
    paths = _paths(root)
    assert paths["receipt"].exists()
    assert not paths["failure"].exists()
    assert not paths["result"].exists()


def test_receipt_mutation_truncation_reorder_and_duplicate_fail_closed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = _root(tmp_path)
    _install_fast_bundle(monkeypatch)
    publication._publish_invented(root)
    data = _paths(root)["receipt"].read_bytes()
    lines = data.splitlines(keepends=True)

    hostile = (
        data[:-1],
        b"".join((lines[0], lines[2], lines[1], *lines[3:])),
        b"".join((lines[0], lines[0], *lines[1:])),
        lines[0].replace(b"attempt_started", b"attempt_changed", 1) + b"".join(lines[1:]),
    )
    for value in hostile:
        with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as captured:
            publication.validate_receipt_bytes(value, expected_source_commit=INVENTED_SOURCE)
        assert captured.value.code == "fixture_v4_publication:receipt"


def test_preexisting_target_and_unsafe_parent_fail_before_render(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = _root(tmp_path)
    calls: list[str] = []

    def forbidden(**_kwargs: object) -> dict[str, bytes]:
        calls.append("render")
        raise AssertionError

    monkeypatch.setattr(publication.fixture, "render_artifacts", forbidden)
    paths = _paths(root)
    paths["selection"].write_bytes(b"occupied")
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as captured:
        publication._publish_invented(root)
    assert captured.value.code == "fixture_v4_publication:output"
    assert calls == []
    assert not paths["receipt"].exists()


def test_validators_reject_resigned_semantic_drift(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = _root(tmp_path)
    _install_fast_bundle(monkeypatch)
    publication._publish_invented(root)
    paths = _paths(root)

    result = canonical.validate_canonical_bytes(paths["result"].read_bytes())
    assert type(result) is dict
    unsigned_result = canonical.unsigned_payload(result)
    unsigned_result["status"] = "fixture_publication_failed"
    resigned_result = canonical.canonical_bytes(canonical.signed_payload(publication.RESULT_DOMAIN, unsigned_result))
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as captured_result:
        publication.validate_result_bytes(
            resigned_result,
            expected_source_commit=INVENTED_SOURCE,
            receipt_bytes=paths["receipt"].read_bytes(),
            artifact_bytes=_artifact_bytes(paths),
        )
    assert captured_result.value.code == "fixture_v4_publication:result"

    receipt = paths["receipt"].read_bytes()
    first = canonical.validate_canonical_bytes(receipt.splitlines(keepends=True)[0])
    assert type(first) is dict
    unsigned_event = canonical.unsigned_payload(first)
    unsigned_event["role"] = "manifest"
    resigned_event = canonical.canonical_bytes(canonical.signed_payload(publication.RECEIPT_DOMAIN, unsigned_event))
    hostile_receipt = resigned_event + b"".join(receipt.splitlines(keepends=True)[1:])
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as captured_receipt:
        publication.validate_receipt_bytes(hostile_receipt, expected_source_commit=INVENTED_SOURCE)
    assert captured_receipt.value.code == "fixture_v4_publication:receipt"


def test_receipt_pairs_and_result_failure_prefixes_bind_exact_bytes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _root(tmp_path)
    _install_fast_bundle(monkeypatch)
    publication._publish_invented(root)
    paths = _paths(root)
    receipt_bytes = paths["receipt"].read_bytes()
    decoded = [canonical.validate_canonical_bytes(line) for line in receipt_bytes.splitlines(keepends=True)]
    assert all(type(event) is dict for event in decoded)
    events = [event for event in decoded if type(event) is dict]

    published = canonical.unsigned_payload(events[2])
    published_identity = dict(published["artifact_identity"])
    published_identity["sha256"] = "2" * 64
    published["artifact_identity"] = published_identity
    mismatched_events = list(events)
    mismatched_events[2] = canonical.signed_payload(publication.RECEIPT_DOMAIN, published)
    mismatched_receipt = _resign_receipt(mismatched_events)
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as pair_error:
        publication.validate_receipt_bytes(mismatched_receipt, expected_source_commit=INVENTED_SOURCE)
    assert pair_error.value.code == "fixture_v4_publication:receipt"

    committed = canonical.unsigned_payload(events[-1])
    committed_identity = dict(committed["artifact_identity"])
    committed_identity["git_blob"] = "3" * 40
    committed["artifact_identity"] = committed_identity
    wrong_result_events = list(events)
    wrong_result_events[-1] = canonical.signed_payload(publication.RECEIPT_DOMAIN, committed)
    wrong_result_receipt = _resign_receipt(wrong_result_events)
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as result_binding:
        publication.validate_result_bytes(
            paths["result"].read_bytes(),
            expected_source_commit=INVENTED_SOURCE,
            receipt_bytes=wrong_result_receipt,
            artifact_bytes=_artifact_bytes(paths),
        )
    assert result_binding.value.code == "fixture_v4_publication:result"

    failure_root = _root(tmp_path / "failure")
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError):
        publication._publish_invented(failure_root, fault=publication._FaultPlan("render"))
    failure_paths = _paths(failure_root)
    failure_receipt = failure_paths["receipt"].read_bytes()
    failure_payload = canonical.validate_canonical_bytes(failure_paths["failure"].read_bytes())
    assert type(failure_payload) is dict
    unsigned_failure = canonical.unsigned_payload(failure_payload)
    prefix = dict(unsigned_failure["receipt_prefix"])
    prefix["sha256"] = "4" * 64
    unsigned_failure["receipt_prefix"] = prefix
    hostile_failure = canonical.canonical_bytes(canonical.signed_payload(publication.FAILURE_DOMAIN, unsigned_failure))
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as failure_binding:
        publication.validate_failure_bytes(
            hostile_failure,
            expected_source_commit=INVENTED_SOURCE,
            receipt_bytes=failure_receipt,
        )
    assert failure_binding.value.code == "fixture_v4_publication:failure"


def test_stable_directory_fd_rejects_symlink_parent_and_survives_parent_swap(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    symlink_root = _root(tmp_path / "symlink")
    fixtures = symlink_root / "tests" / "fixtures"
    fixtures.rmdir()
    attacker = symlink_root / "attacker"
    attacker.mkdir()
    fixtures.symlink_to(attacker, target_is_directory=True)
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as unsafe_parent:
        publication._publish_invented(symlink_root)
    assert unsafe_parent.value.code == "fixture_v4_publication:output"
    assert list(attacker.iterdir()) == []

    root = _root(tmp_path / "race")
    _install_fast_bundle(monkeypatch)
    original_create = publication._create_bytes_at
    swapped = False

    def swap_parent(parent_fd: int, name: str, data: bytes, *, write_code: str, readback_code: str) -> None:
        nonlocal swapped
        if not swapped:
            swapped = True
            original_parent = root / "tests" / "fixtures"
            retained_parent = root / "tests" / "fixtures-retained"
            original_parent.rename(retained_parent)
            replacement = root / "replacement"
            replacement.mkdir()
            original_parent.symlink_to(replacement, target_is_directory=True)
        original_create(parent_fd, name, data, write_code=write_code, readback_code=readback_code)

    monkeypatch.setattr(publication, "_create_bytes_at", swap_parent)
    result = publication._publish_invented(root)
    assert result["status"] == "fixture_publication_passed"
    retained = root / "tests" / "fixtures-retained"
    assert {path.name for path in retained.iterdir()} == {
        Path(relative).name for relative in publication.TARGET_RELATIVE_PATHS.values() if "failure" not in relative
    }
    assert list((root / "replacement").iterdir()) == []


def test_no_replace_race_retains_existing_target_and_one_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _root(tmp_path)
    _install_fast_bundle(monkeypatch)
    original_create = publication._create_bytes_at
    injected = False

    def race_create(parent_fd: int, name: str, data: bytes, *, write_code: str, readback_code: str) -> None:
        nonlocal injected
        if not injected:
            injected = True
            fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644, dir_fd=parent_fd)
            os.write(fd, b"raced")
            os.fsync(fd)
            os.close(fd)
        original_create(parent_fd, name, data, write_code=write_code, readback_code=readback_code)

    monkeypatch.setattr(publication, "_create_bytes_at", race_create)
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as captured:
        publication._publish_invented(root)
    assert captured.value.code == "fixture_v4_publication:write"
    paths = _paths(root)
    assert paths["manifest"].read_bytes() == b"raced"
    receipt = paths["receipt"].read_bytes()
    failure = publication.validate_failure_bytes(
        paths["failure"].read_bytes(),
        expected_source_commit=INVENTED_SOURCE,
        receipt_bytes=receipt,
    )
    assert failure["stage"] == "fixture_v4_publication:write"
    assert not paths["result"].exists()


def test_repository_verifier_accepts_exact_frozen_source_at_clean_preflight_descendant(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, source_commit = _synthetic_frozen_repository(tmp_path, monkeypatch)
    publication._verify_repository_source(root, source_commit)

    related = publication.RELATED_SOURCE_PATHS[0]
    (root / related).write_bytes(b"unstaged drift\n")
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as unstaged:
        publication._verify_repository_source(root, source_commit)
    assert unstaged.value.code == "fixture_v4_publication:index"
    _git(root, "restore", "--worktree", "--", related)

    (root / related).write_bytes(b"staged drift\n")
    _git(root, "add", "--", related)
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as staged:
        publication._verify_repository_source(root, source_commit)
    assert staged.value.code == "fixture_v4_publication:index"
    _git(root, "restore", "--staged", "--worktree", "--", related)

    monkeypatch.setattr(publication, "PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB", "7" * 40)
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as historical_identity:
        publication._verify_repository_source(root, source_commit)
    assert historical_identity.value.code == "fixture_v4_publication:source"


def test_repository_verifier_normalizes_source_and_index_failures(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, source_commit = _synthetic_frozen_repository(tmp_path, monkeypatch)
    index_path = root / ".git" / "index"
    hostile_index = bytearray(index_path.read_bytes())
    tree_offset = hostile_index.find(b"TREE", 12, len(hostile_index) - 20)
    assert tree_offset > 0
    hostile_index[tree_offset:tree_offset + 4] = b"ABCD"
    hostile_index[-20:] = hashlib.sha1(hostile_index[:-20], usedforsecurity=False).digest()
    index_path.write_bytes(hostile_index)
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as malformed_index:
        publication._verify_repository_source(root, source_commit)
    assert malformed_index.value.code == "fixture_v4_publication:index"

    root2, source_commit2 = _synthetic_frozen_repository(tmp_path / "second", monkeypatch)
    (root2 / "unrelated.txt").write_bytes(b"unrelated\n")
    _git(root2, "add", "--", "unrelated.txt")
    _git(root2, "commit", "-q", "-m", "unrelated descendant")
    descendant = _git(root2, "rev-parse", "HEAD")
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as descendant_error:
        publication._verify_repository_source(root2, descendant)
    assert descendant_error.value.code == "fixture_v4_publication:source"

    original_run = publication.subprocess.run

    def unexpected(*_args: object, **_kwargs: object) -> subprocess.CompletedProcess[str]:
        raise RuntimeError("invented")

    monkeypatch.setattr(publication.subprocess, "run", unexpected)
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as normalized:
        publication._verify_repository_source(root2, source_commit2)
    assert normalized.value.code == "fixture_v4_publication:source"
    monkeypatch.setattr(publication.subprocess, "run", original_run)


def test_source_has_fixed_cli_no_output_override_and_no_predecessor_fixture_capability() -> None:
    source_path = Path(publication.__file__)
    source = source_path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    assert "language_mechanics_v4_fixture" in imports
    assert not any(
        name.startswith((
            "language_mechanics_v1_fixture",
            "language_mechanics_v2_fixture",
            "language_mechanics_v3_fixture",
            "language_mechanics_v2_selection",
            "language_mechanics_v3_selection",
        ))
        for name in imports
    )
    assert "--publish" in source
    assert "--source-commit" in source
    for forbidden in ("--output", "--root", "--path", "--partition", "--seed", "--retry", "--force", "--overwrite"):
        assert forbidden not in source
    assert "language_mechanics_v3_selection.json" not in source
    assert "language_mechanics_v3_final.json" not in source


def test_public_errors_never_expose_rejected_content() -> None:
    secret = "/private/example/never-report"
    with pytest.raises(publication.LanguageMechanicsV4FixturePublicationError) as captured:
        publication._source_commit(secret)
    assert str(captured.value) == "fixture_v4_publication:source"
    assert secret not in str(captured.value)
    assert captured.value.args == ("fixture_v4_publication:source",)
