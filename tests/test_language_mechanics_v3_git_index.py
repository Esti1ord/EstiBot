from __future__ import annotations

import ast
from dataclasses import FrozenInstanceError
import hashlib
import inspect

import pytest

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v3_git_index as owner


SOURCE = "a" * 40


def _oracle_entry(
    path: bytes,
    *,
    version: int = 2,
    mode: int = 0o100644,
    object_id: bytes = b"\x11" * 20,
    stage: int = 0,
    assume_valid: bool = False,
    extended_word: int | None = None,
) -> bytes:
    """Build one invented v2/v3 entry without using the owner's builders."""
    flags = min(len(path), 0x0FFF) | (stage << 12)
    if assume_valid:
        flags |= 0x8000
    if extended_word is not None:
        flags |= 0x4000
    base = bytearray(62)
    base[24:28] = mode.to_bytes(4, "big")
    base[40:60] = object_id
    base[60:62] = flags.to_bytes(2, "big")
    raw = bytes(base)
    if extended_word is not None and version == 3:
        raw += extended_word.to_bytes(2, "big")
    raw += path + b"\0"
    return raw + b"\0" * ((-len(raw)) % 8)


def _oracle_index(
    version: int,
    entries: tuple[bytes, ...],
    *,
    tree_payload: bytes | None = None,
) -> bytes:
    """Build invented index bytes independently from the owner implementation."""
    body = b"DIRC" + version.to_bytes(4, "big") + len(entries).to_bytes(4, "big")
    body += b"".join(entries)
    if tree_payload is not None:
        body += b"TREE" + len(tree_payload).to_bytes(4, "big") + tree_payload
    return body + hashlib.sha1(body, usedforsecurity=False).digest()


def _error_code(call) -> str:
    with pytest.raises(owner.LanguageMechanicsV3GitIndexError) as failure:
        call()
    return failure.value.code


def _unlock(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "PHASE17A_OWNER_IMPLEMENTATION_COMMIT",
        "PHASE17A_OWNER_IMPLEMENTATION_GIT_BLOB",
        "PHASE17A_OWNER_TEST_GIT_BLOB",
        "PHASE17A_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT",
    ):
        monkeypatch.setattr(owner, name, "b" * 40)


def _observe(case: owner.GitIndexConformanceCase) -> tuple[owner.GitIndexSnapshot | None, str | None]:
    try:
        snapshot = owner.parse_index(case.index_bytes, related_paths=case.related_paths)
        owner.validate_related_projection(snapshot, case.expected_entries)
        return snapshot, None
    except owner.LanguageMechanicsV3GitIndexError as exc:
        return None, exc.code


def test_protocol_constants_locked_identity_and_exact_orders() -> None:
    assert owner.PHASE17A_PROTOCOL_COMMIT == "6f8e873f6a7610cffbdf7463b304413618649997"
    assert owner.PHASE17A_PROTOCOL_PRE_ANCHOR_GIT_BLOB == "6a5f4fbd5337e908f9e99f5798e18d9f42c93041"
    assert owner.PHASE17A_PROTOCOL_DOCUMENTATION_ANCHOR_COMMIT == "850fa25aef49f08b2221e0ec56b92666578933e4"
    assert owner.PHASE17A_OWNER_IMPLEMENTATION_COMMIT == "0" * 40
    assert owner.PHASE17A_OWNER_IMPLEMENTATION_GIT_BLOB == "0" * 40
    assert owner.PHASE17A_OWNER_TEST_GIT_BLOB == "0" * 40
    assert owner.PHASE17A_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT == "0" * 40
    assert owner.POSITIVE_VECTOR_COUNT == 11
    assert owner.HOSTILE_VECTOR_COUNT == 65
    assert owner.TOTAL_VECTOR_COUNT == 76
    assert len(owner.POSITIVE_VECTOR_ORDER) == 11
    assert len(owner.HOSTILE_VECTOR_ORDER) == 65
    assert owner.CONTRACT_BRANCH_ID_ORDER == (*owner.ERROR_CODE_ORDER, *owner.SUCCESS_BRANCH_IDS)
    assert tuple(owner.__all__) == owner.PUBLIC_API_ORDER


def test_all_76_vectors_have_exact_order_and_outcome() -> None:
    cases = owner.conformance_cases()
    assert len(cases) == 76
    assert tuple(case.name for case in cases[:11]) == owner.POSITIVE_VECTOR_ORDER
    assert tuple(case.name for case in cases[11:]) == owner.HOSTILE_VECTOR_ORDER
    assert len({case.name for case in cases}) == 76
    for index, case in enumerate(cases):
        snapshot, observed = _observe(case)
        assert observed == case.expected_error, case.name
        if index < 11:
            assert snapshot is not None
            assert snapshot.version == case.expected_version
            assert snapshot.declared_entry_count == case.expected_entry_count
            assert snapshot.extension_count == case.expected_extension_count
            assert snapshot.tree_payload_size == case.expected_tree_payload_size
        else:
            assert snapshot is None


def test_cases_are_fresh_and_immutable() -> None:
    first = owner.conformance_cases()
    second = owner.conformance_cases()
    assert first == second and first is not second
    assert all(left is not right for left, right in zip(first, second))
    assert all(
        not left.expected_entries or left.expected_entries is not right.expected_entries
        for left, right in zip(first, second)
    )
    assert all(
        left_entry is not right_entry
        for left, right in zip(first, second)
        for left_entry, right_entry in zip(left.expected_entries, right.expected_entries)
    )
    with pytest.raises(FrozenInstanceError):
        first[0].name = "changed"  # type: ignore[misc]
    forged = object.__new__(owner.GitIndexConformanceCase)
    object.__setattr__(forged, "name", "changed")
    assert owner.conformance_cases()[0].name == owner.POSITIVE_VECTOR_ORDER[0]


def test_positive_v3_flags_modes_projection_and_tree_opacity() -> None:
    by_name = {case.name: case for case in owner.conformance_cases()[:11]}
    skip, _ = _observe(by_name["v3_skip_worktree_extended"])
    intent, _ = _observe(by_name["v3_intent_to_add_opaque_object"])
    both, _ = _observe(by_name["v3_skip_and_intent_extended"])
    multiple, _ = _observe(by_name["multiple_related_with_unrelated_projection"])
    assert skip and skip.extended_entry_count == 1 and skip.skip_worktree_count == 1
    assert intent and intent.intent_to_add_count == 1
    assert both and both.skip_worktree_count == 1 and both.intent_to_add_count == 1
    assert multiple and multiple.unrelated_entry_count == 2
    assert tuple(entry.path for entry in multiple.related_entries) == ("src/a.py", "src/b.py")
    assert all(entry.mode in owner.RELATED_MODES for entry in multiple.related_entries)
    empty, _ = _observe(by_name["v2_empty_tree_extension"])
    nonempty, _ = _observe(by_name["v2_nonempty_tree_extension"])
    assert empty and empty.extension_count == 1 and empty.tree_payload_size == 0
    assert nonempty and nonempty.extension_count == 1 and nonempty.tree_payload_size == 6
    assert not hasattr(nonempty, "tree_payload")


def test_exact_type_admission_and_constructor_errors() -> None:
    valid = owner.conformance_cases()[0]

    class BytesSubclass(bytes):
        pass

    class TupleSubclass(tuple):
        pass

    class StrSubclass(str):
        pass

    with pytest.raises(owner.LanguageMechanicsV3GitIndexError) as failure:
        owner.parse_index(BytesSubclass(valid.index_bytes), related_paths=valid.related_paths)
    assert failure.value.code == "index_v3:type"
    for related in (["src/owner.py"], TupleSubclass(("src/owner.py",)), (1,)):
        with pytest.raises(owner.LanguageMechanicsV3GitIndexError) as failure:
            owner.parse_index(valid.index_bytes, related_paths=related)
        assert failure.value.code == "index_v3:related_scope"
    with pytest.raises(owner.LanguageMechanicsV3GitIndexError, match="entry_mode"):
        owner.ExpectedRelatedEntry("src/a", True, "1" * 40)
    with pytest.raises(owner.LanguageMechanicsV3GitIndexError, match="entry_object_id"):
        owner.ExpectedRelatedEntry("src/a", 0o100644, "X" * 40)
    with pytest.raises(owner.LanguageMechanicsV3GitIndexError, match="entry_flags"):
        owner.ExpectedRelatedEntry("src/a", 0o100644, "1" * 40, stage=1)
    with pytest.raises(owner.LanguageMechanicsV3GitIndexError, match="entry_extended"):
        owner.ExpectedRelatedEntry("src/a", 0o100644, "1" * 40, skip_worktree=1)  # type: ignore[arg-type]
    with pytest.raises(owner.LanguageMechanicsV3GitIndexError, match="conformance_case"):
        owner.GitIndexConformanceCase("Bad", b"", (), (), None, 2, 0, 0, 0)
    for constructor in (
        lambda: owner.ExpectedRelatedEntry(StrSubclass("src/a"), 0o100644, "1" * 40),
        lambda: owner.RelatedIndexEntry(
            StrSubclass("src/a"), 0o100644, "1" * 40, 0, False, False, False,
        ),
    ):
        with pytest.raises(owner.LanguageMechanicsV3GitIndexError) as failure:
            constructor()
        assert failure.value.code == "index_v3:type"


def test_independent_oracle_exact_path_related_and_tree_boundaries() -> None:
    longest = b"a" * owner.MAX_PATH_BYTES
    longest_data = _oracle_index(3, (_oracle_entry(longest, version=3),))
    longest_snapshot = owner.parse_index(longest_data, related_paths=(longest.decode(),))
    assert longest_snapshot.related_entries[0].path == longest.decode()
    assert longest_snapshot.entries_end_offset == 12 + len(_oracle_entry(longest, version=3))

    paths = tuple(f"related/{index:02d}" for index in range(owner.MAX_RELATED_PATHS))
    related_data = _oracle_index(
        2,
        tuple(_oracle_entry(path.encode(), object_id=index.to_bytes(20, "big")) for index, path in enumerate(paths)),
    )
    related_snapshot = owner.parse_index(related_data, related_paths=paths)
    assert len(related_snapshot.related_entries) == owner.MAX_RELATED_PATHS
    assert tuple(entry.path for entry in related_snapshot.related_entries) == paths
    assert related_snapshot.unrelated_entry_count == 0

    payload = b"t" * owner.MAX_TREE_PAYLOAD_BYTES
    tree_data = _oracle_index(2, (_oracle_entry(b"tree/max"),), tree_payload=payload)
    tree_snapshot = owner.parse_index(tree_data, related_paths=("tree/max",))
    assert tree_snapshot.extension_count == 1
    assert tree_snapshot.tree_payload_size == owner.MAX_TREE_PAYLOAD_BYTES
    assert not hasattr(tree_snapshot, "tree_payload")


def test_independent_oracle_exact_entry_count_and_maximum_input_admission() -> None:
    filler = b"a" * 91
    entries = tuple(
        _oracle_entry(f"{index:05d}/".encode() + filler)
        for index in range(owner.MAX_ENTRY_COUNT)
    )
    assert len(entries) == owner.MAX_ENTRY_COUNT
    assert {len(entry) for entry in entries} == {160}
    payload_size = owner.MAX_INDEX_BYTES - 12 - sum(map(len, entries)) - 8 - 20
    assert 0 <= payload_size <= owner.MAX_TREE_PAYLOAD_BYTES
    data = _oracle_index(2, entries, tree_payload=b"m" * payload_size)
    assert len(data) == owner.MAX_INDEX_BYTES
    first_path = "00000/" + filler.decode()
    snapshot = owner.parse_index(data, related_paths=(first_path,))
    assert snapshot.declared_entry_count == owner.MAX_ENTRY_COUNT
    assert snapshot.parsed_entry_count == owner.MAX_ENTRY_COUNT
    assert snapshot.unrelated_entry_count == owner.MAX_ENTRY_COUNT - 1
    assert snapshot.tree_payload_size == payload_size
    assert _error_code(lambda: owner.parse_index(data + b"x", related_paths=(first_path,))) == "index_v3:size"


def test_object_ids_are_opaque_with_and_without_intent_to_add() -> None:
    specs = (
        (b"opaque/a", b"\0" * 20, None),
        (b"opaque/b", b"\x21" * 20, None),
        (b"opaque/c", b"\0" * 20, 0x2000),
        (b"opaque/d", b"\x42" * 20, 0x2000),
    )
    data = _oracle_index(
        3,
        tuple(
            _oracle_entry(path, version=3, object_id=object_id, extended_word=extended_word)
            for path, object_id, extended_word in specs
        ),
    )
    paths = tuple(path.decode() for path, _object_id, _extended_word in specs)
    snapshot = owner.parse_index(data, related_paths=paths)
    assert tuple(entry.object_id for entry in snapshot.related_entries) == (
        "0" * 40, "21" * 20, "0" * 40, "42" * 20,
    )
    assert tuple(entry.intent_to_add for entry in snapshot.related_entries) == (False, False, True, True)
    expected = tuple(
        owner.ExpectedRelatedEntry(path, 0o100644, object_id, intent_to_add=intent)
        for path, object_id, intent in zip(
            paths,
            ("0" * 40, "21" * 20, "0" * 40, "42" * 20),
            (False, False, True, True),
        )
    )
    assert owner.validate_related_projection(snapshot, expected) is snapshot


def test_projection_requires_exact_snapshot_and_expected_tuple() -> None:
    case = owner.conformance_cases()[0]
    snapshot = owner.parse_index(case.index_bytes, related_paths=case.related_paths)
    assert owner.validate_related_projection(snapshot, case.expected_entries) is snapshot
    for supplied_snapshot, supplied_expected in ((object(), case.expected_entries), (snapshot, list(case.expected_entries))):
        with pytest.raises(owner.LanguageMechanicsV3GitIndexError) as failure:
            owner.validate_related_projection(supplied_snapshot, supplied_expected)
        assert failure.value.code == "index_v3:type"


def test_locked_conformance_checks_source_then_anchor() -> None:
    with pytest.raises(owner.LanguageMechanicsV3GitIndexError) as failure:
        owner.run_conformance(source_commit="A" * 40)
    assert failure.value.code == "index_v3:source_commit"
    with pytest.raises(owner.LanguageMechanicsV3GitIndexError) as failure:
        owner.run_conformance(source_commit=SOURCE)
    assert failure.value.code == "index_v3:anchor_unpinned"


def test_conformance_result_exact_76_vectors_coverage_privacy_and_replay(monkeypatch) -> None:
    _unlock(monkeypatch)
    result = owner.run_conformance(source_commit=SOURCE)
    data = canonical.canonical_bytes(result)
    repeated = owner.conformance_bytes(source_commit=SOURCE)
    assert repeated == data
    assert owner.validate_conformance_result(result, expected_canonical_bytes=data) == result
    assert result["schema"] == owner.CONFORMANCE_RESULT_SCHEMA
    assert len(result["positive_vectors"]) == 11
    assert len(result["hostile_vectors"]) == 65
    assert result["aggregate_counts"] == {
        "positive_vectors": 11, "positive_passes": 11, "hostile_vectors": 65,
        "hostile_passes": 65, "total_vectors": 76, "total_passes": 76,
    }
    branches = result["coverage"]["contract_branches"]
    assert list(branches) == list(owner.CONTRACT_BRANCH_ID_ORDER)
    assert set(branches) == set(owner.CONTRACT_BRANCH_ID_ORDER)
    assert all(branches.values())
    assert all(value == 0 for value in result["external_and_private_counts"].values())
    assert all(value is False for value in result["evidence_claims"].values())
    assert result["aggregate_privacy_verified"] is True
    assert canonical.verify_domain_signature(owner.CONFORMANCE_SIGNATURE_DOMAIN, result)
    assert b"src/owner.py" not in data
    assert (b"11" * 20) not in data
    assert b"opaque-v3" not in data


def test_result_tamper_signature_schema_replay_privacy_and_canonical_mapping(monkeypatch) -> None:
    _unlock(monkeypatch)
    result = owner.run_conformance(source_commit=SOURCE)
    data = canonical.canonical_bytes(result)
    bad_signature = dict(result)
    bad_signature["replay_signature_sha256"] = "0" * 64
    with pytest.raises(owner.LanguageMechanicsV3GitIndexError) as failure:
        owner.validate_conformance_result(bad_signature)
    assert failure.value.code == "index_v3:result_signature"
    unsigned = canonical.unsigned_payload(result)
    unsigned["status"] = "changed"
    forged = canonical.signed_payload(owner.CONFORMANCE_SIGNATURE_DOMAIN, unsigned)
    with pytest.raises(owner.LanguageMechanicsV3GitIndexError) as failure:
        owner.validate_conformance_result(forged)
    assert failure.value.code == "index_v3:result_schema"
    with pytest.raises(owner.LanguageMechanicsV3GitIndexError) as failure:
        owner.validate_conformance_result(
            result,
            expected_canonical_bytes=canonical.canonical_bytes({"different": True}),
        )
    assert failure.value.code == "index_v3:result_replay"
    leaked = dict(result)
    leaked["path"] = "/private"
    with pytest.raises(owner.LanguageMechanicsV3GitIndexError) as failure:
        owner.validate_conformance_result(leaked)
    assert failure.value.code == "index_v3:privacy"
    relative_leak = dict(result)
    relative_leak["unexpected"] = "private/relative"
    with pytest.raises(owner.LanguageMechanicsV3GitIndexError) as failure:
        owner.validate_conformance_result(relative_leak)
    assert failure.value.code == "index_v3:privacy"
    cyclic: dict[str, object] = {}
    cyclic["cycle"] = cyclic
    with pytest.raises(owner.LanguageMechanicsV3GitIndexError) as failure:
        owner.validate_conformance_result(cyclic)
    assert failure.value.code == "index_v3:privacy"
    monkeypatch.setattr(canonical, "signed_payload", lambda *_args, **_kwargs: (_ for _ in ()).throw(canonical.CanonicalError(canonical.CANONICAL_TYPE)))
    with pytest.raises(owner.LanguageMechanicsV3GitIndexError) as failure:
        owner.run_conformance(source_commit=SOURCE)
    assert failure.value.code == "index_v3:canonical"


def test_cli_import_default_help_invalid_and_locked_are_inert(monkeypatch, capsys) -> None:
    monkeypatch.setattr(owner, "conformance_bytes", lambda **_kwargs: pytest.fail("locked/default must not run vectors"))
    assert owner.main([]) == 0
    assert capsys.readouterr().out == ""
    with pytest.raises(SystemExit) as help_exit:
        owner.main(["--help"])
    assert help_exit.value.code == 0
    capsys.readouterr()
    for args in (
        ["--source-commit", SOURCE, "--conformance"],
        ["--conformance", "--source-commit", SOURCE, "--output", "private"],
        ["--conformance", "--conformance", "--source-commit", SOURCE],
    ):
        assert owner.main(args) == 2
        assert canonical.validate_canonical_bytes(capsys.readouterr().out.encode()) == {"status": "index_v3:invalid_arguments"}
    monkeypatch.undo()
    assert owner.main(["--conformance", "--source-commit", SOURCE]) == 2
    assert canonical.validate_canonical_bytes(capsys.readouterr().out.encode()) == {"status": "index_v3:anchor_unpinned"}


def test_cli_conformance_exact_shape_uses_only_in_memory_bytes(monkeypatch, capsys) -> None:
    calls: list[str] = []

    def fake(*, source_commit):
        calls.append(source_commit)
        return b"{}\n"

    monkeypatch.setattr(owner, "conformance_bytes", fake)
    assert owner.main(["--conformance", "--source-commit", SOURCE]) == 0
    assert capsys.readouterr().out == "{}\n"
    assert calls == [SOURCE]


def test_static_owner_is_standard_library_bytes_only_and_has_no_spent_or_future_owner() -> None:
    source = inspect.getsource(owner)
    tree = ast.parse(source)
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert not imported & {
        "os", "pathlib", "subprocess", "socket", "requests", "httpx", "runtime",
        "search", "language_mechanics_v2_selection", "language_mechanics_v2_fixture",
        "language_mechanics_v2_study",
    }
    assert "open(" not in source
    assert "read_bytes" not in source
    assert "read_text" not in source
    assert ".git/index" not in source
    assert "language_mechanics_v2_selection" not in source
    assert "language_mechanics_v3_selection" not in source
    assert "language_mechanics_v3_final" not in source
    assert "json.dumps" not in source and "json.loads" not in source
    assert "Path(" not in source


def test_branch_and_vector_orders_are_unique_and_complete() -> None:
    assert len(owner.ERROR_CODE_ORDER) == len(set(owner.ERROR_CODE_ORDER))
    assert len(owner.SUCCESS_BRANCH_IDS) == len(set(owner.SUCCESS_BRANCH_IDS))
    assert len(owner.CONTRACT_BRANCH_ID_ORDER) == len(set(owner.CONTRACT_BRANCH_ID_ORDER))
    assert all(code.startswith("index_v3:") for code in owner.ERROR_CODE_ORDER)
    assert all(branch.startswith("success:") for branch in owner.SUCCESS_BRANCH_IDS)
    hostile_codes = {case.expected_error for case in owner.conformance_cases()[11:]}
    assert {
        "index_v3:size", "index_v3:related_scope", "index_v3:checksum", "index_v3:header",
        "index_v3:version", "index_v3:entry_count", "index_v3:entry_truncated",
        "index_v3:entry_flags", "index_v3:entry_extended", "index_v3:entry_mode",
        "index_v3:entry_path", "index_v3:entry_order", "index_v3:entry_padding",
        "index_v3:related_missing", "index_v3:related_mismatch", "index_v3:extension_header",
        "index_v3:extension_signature", "index_v3:extension_count", "index_v3:extension_size",
        "index_v3:extension_boundary",
    } <= hostile_codes


def test_independent_contract_branch_evidence_is_complete(monkeypatch, capsys) -> None:
    cases = owner.conformance_cases()
    by_name = {case.name: case for case in cases}
    error_evidence = {
        observed
        for case in cases[owner.POSITIVE_VECTOR_COUNT:]
        for _snapshot, observed in (_observe(case),)
        if observed is not None
    }

    class BytesSubclass(bytes):
        pass

    error_evidence.add(_error_code(
        lambda: owner.parse_index(
            BytesSubclass(by_name["v2_no_extension_single_related"].index_bytes),
            related_paths=("src/owner.py",),
        )
    ))
    error_evidence.add(_error_code(lambda: owner.ExpectedRelatedEntry("src/a", 0o100644, "X" * 40)))
    error_evidence.add(_error_code(lambda: owner.GitIndexConformanceCase("Bad", b"", (), (), None, 2, 0, 0, 0)))
    error_evidence.add(_error_code(lambda: owner.run_conformance(source_commit="A" * 40)))
    error_evidence.add(_error_code(lambda: owner.run_conformance(source_commit=SOURCE)))

    with monkeypatch.context() as unlocked:
        _unlock(unlocked)
        result = owner.run_conformance(source_commit=SOURCE)
        canonical_bytes = canonical.canonical_bytes(result)

        bad_signature = dict(result)
        bad_signature["replay_signature_sha256"] = "0" * 64
        error_evidence.add(_error_code(lambda: owner.validate_conformance_result(bad_signature)))

        unsigned = canonical.unsigned_payload(result)
        unsigned["status"] = "changed"
        bad_schema = canonical.signed_payload(owner.CONFORMANCE_SIGNATURE_DOMAIN, unsigned)
        error_evidence.add(_error_code(lambda: owner.validate_conformance_result(bad_schema)))
        error_evidence.add(_error_code(
            lambda: owner.validate_conformance_result(
                result,
                expected_canonical_bytes=canonical.canonical_bytes({"different": True}),
            )
        ))

        leaked = dict(result)
        leaked["unexpected"] = "private/relative"
        error_evidence.add(_error_code(lambda: owner.validate_conformance_result(leaked)))

        original_signed_payload = canonical.signed_payload
        unlocked.setattr(
            canonical,
            "signed_payload",
            lambda *_args, **_kwargs: (_ for _ in ()).throw(
                canonical.CanonicalError(canonical.CANONICAL_TYPE)
            ),
        )
        error_evidence.add(_error_code(lambda: owner.run_conformance(source_commit=SOURCE)))
        unlocked.setattr(canonical, "signed_payload", original_signed_payload)

        assert owner.validate_conformance_result(result, expected_canonical_bytes=canonical_bytes) == result

    assert owner.main(["--source-commit", SOURCE, "--conformance"]) == 2
    assert canonical.validate_canonical_bytes(capsys.readouterr().out.encode()) == {
        "status": "index_v3:invalid_arguments",
    }
    error_evidence.add("index_v3:invalid_arguments")

    success_evidence: set[str] = set()
    v2 = owner.parse_index(
        by_name["v2_no_extension_single_related"].index_bytes,
        related_paths=by_name["v2_no_extension_single_related"].related_paths,
    )
    assert v2.version == 2
    success_evidence.update({
        "success:v2", "success:name_exact_length", "success:no_extended_word",
        "success:mode_regular", "success:padding", "success:single_related",
        "success:no_extension",
    })

    long_case = by_name["v3_long_path_length_sentinel"]
    long_snapshot = owner.parse_index(long_case.index_bytes, related_paths=long_case.related_paths)
    assert long_snapshot.version == 3 and len(long_snapshot.related_entries[0].path.encode()) == 4095
    success_evidence.update({"success:v3", "success:name_length_sentinel"})

    assume, _ = _observe(by_name["v3_assume_valid_base_flag"])
    skip, _ = _observe(by_name["v3_skip_worktree_extended"])
    intent, _ = _observe(by_name["v3_intent_to_add_opaque_object"])
    both, _ = _observe(by_name["v3_skip_and_intent_extended"])
    assert assume and assume.related_entries[0].assume_valid
    assert skip and skip.related_entries[0].skip_worktree
    assert intent and intent.related_entries[0].intent_to_add
    assert both and both.related_entries[0].skip_worktree and both.related_entries[0].intent_to_add
    success_evidence.update({
        "success:assume_valid", "success:skip_worktree", "success:intent_to_add",
        "success:skip_and_intent",
    })

    executable_data = _oracle_index(2, (_oracle_entry(b"exec", mode=0o100755),))
    executable = owner.parse_index(executable_data, related_paths=("exec",))
    assert executable.related_entries[0].mode == 0o100755
    success_evidence.add("success:mode_executable")

    for path, mode, branch in (
        (b"a", 0o120000, "success:mode_symlink_unrelated"),
        (b"b", 0o160000, "success:mode_gitlink_unrelated"),
    ):
        unrelated_data = _oracle_index(
            2,
            (_oracle_entry(path, mode=mode), _oracle_entry(b"z")),
        )
        unrelated = owner.parse_index(unrelated_data, related_paths=("z",))
        assert unrelated.unrelated_entry_count == 1
        success_evidence.add(branch)
    success_evidence.add("success:unrelated_suppressed")

    multiple_case = by_name["multiple_related_with_unrelated_projection"]
    multiple = owner.parse_index(multiple_case.index_bytes, related_paths=multiple_case.related_paths)
    assert len(multiple.related_entries) == 2
    success_evidence.add("success:multiple_related")
    assert owner.validate_related_projection(multiple, multiple_case.expected_entries) is multiple
    success_evidence.add("success:projection_exact")

    empty, _ = _observe(by_name["v2_empty_tree_extension"])
    nonempty, _ = _observe(by_name["v2_nonempty_tree_extension"])
    assert empty and empty.extension_count == 1 and empty.tree_payload_size == 0
    assert nonempty and nonempty.extension_count == 1 and nonempty.tree_payload_size > 0
    success_evidence.update({"success:tree_empty", "success:tree_nonempty"})

    with monkeypatch.context() as unlocked:
        _unlock(unlocked)
        result = owner.run_conformance(source_commit=SOURCE)
        data = canonical.canonical_bytes(result)
        assert canonical.verify_domain_signature(owner.CONFORMANCE_SIGNATURE_DOMAIN, result)
        assert owner.validate_conformance_result(result, expected_canonical_bytes=data) == result
        success_evidence.update({"success:result_signature", "success:result_expected_bytes"})

    assert owner.main([]) == 0
    assert capsys.readouterr().out == ""
    success_evidence.add("success:cli_inert")
    cli_calls: list[str] = []
    monkeypatch.setattr(
        owner,
        "conformance_bytes",
        lambda *, source_commit: cli_calls.append(source_commit) or b"{}\n",
    )
    assert owner.main(["--conformance", "--source-commit", SOURCE]) == 0
    assert capsys.readouterr().out == "{}\n"
    assert cli_calls == [SOURCE]
    success_evidence.add("success:cli_conformance")

    observed_evidence = error_evidence | success_evidence
    assert error_evidence == set(owner.ERROR_CODE_ORDER)
    assert success_evidence == set(owner.SUCCESS_BRANCH_IDS)
    assert observed_evidence == set(owner.CONTRACT_BRANCH_ID_ORDER)
