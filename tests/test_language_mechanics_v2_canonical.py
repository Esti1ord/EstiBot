from __future__ import annotations

import ast
import hashlib
from pathlib import Path

import pytest

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v2_conformance as conformance


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / conformance.CONFORMANCE_ARTIFACT
ARTIFACT_SHA256 = "a35288a1f0e60ab15841e6a5718cfd638cac6dff22c371847fe9e15cf00d7a60"


def _error_code(callable_, *args: object) -> str:
    with pytest.raises(canonical.CanonicalError) as caught:
        callable_(*args)
    assert str(caught.value) == caught.value.code
    assert repr(caught.value) == f"CanonicalError('{caught.value.code}')"
    assert caught.value.__cause__ is None
    assert caught.value.__context__ is None
    return caught.value.code


def test_frozen_serialization_is_unicode_preserving_compact_and_exact() -> None:
    value = {
        "z": ["群聊自然表达", "🙂", "🚀"],
        "a": {"precomposed": "é", "decomposed": "e\u0301"},
    }
    data = canonical.canonical_bytes(value)

    assert data == (
        '{"a":{"decomposed":"é","precomposed":"é"},'
        '"z":["群聊自然表达","🙂","🚀"]}\n'
    ).encode("utf-8")
    assert b"\\u7fa4" not in data
    assert data.endswith(b"\n") and not data.endswith(b"\n\n")
    assert canonical.validate_canonical_bytes(data) == value
    assert canonical.strict_loads(data) == value


def test_canonical_tree_accepts_only_exact_builtin_json_types() -> None:
    class DictSubclass(dict):
        def items(self):
            raise AssertionError("container hook must not run")

    class ListSubclass(list):
        def __iter__(self):
            raise AssertionError("container hook must not run")

    class StringSubclass(str):
        pass

    class IntegerSubclass(int):
        pass

    class FloatSubclass(float):
        pass

    class ConversionTrap:
        def __str__(self) -> str:
            raise AssertionError("conversion hook must not run")

        def __iter__(self):
            raise AssertionError("conversion hook must not run")

        def __int__(self) -> int:
            raise AssertionError("conversion hook must not run")

        def __float__(self) -> float:
            raise AssertionError("conversion hook must not run")

        def __index__(self) -> int:
            raise AssertionError("conversion hook must not run")

        def items(self):
            raise AssertionError("conversion hook must not run")

    hostile = (
        DictSubclass(a=1),
        ListSubclass([1]),
        StringSubclass("value"),
        IntegerSubclass(1),
        FloatSubclass(1.0),
        {StringSubclass("key"): 1},
        {"value": ConversionTrap()},
        (1, 2),
    )
    for value in hostile:
        assert _error_code(canonical.canonical_bytes, value) == canonical.CANONICAL_TYPE

    cycle: list[object] = []
    cycle.append(cycle)
    assert _error_code(canonical.canonical_bytes, cycle) == canonical.CANONICAL_TYPE

    mutual_list: list[object] = []
    mutual_dict: dict[str, object] = {"child": mutual_list}
    mutual_list.append(mutual_dict)
    assert _error_code(canonical.canonical_bytes, mutual_dict) == canonical.CANONICAL_TYPE

    shared: list[object] = ["safe"]
    assert canonical.canonical_bytes({"left": shared, "right": shared}) == (
        b'{"left":["safe"],"right":["safe"]}\n'
    )
    assert _error_code(canonical.canonical_bytes, {"value": float("nan")}) == canonical.CANONICAL_NONFINITE
    assert _error_code(canonical.canonical_bytes, {"value": float("inf")}) == canonical.CANONICAL_NONFINITE
    assert _error_code(canonical.canonical_bytes, {"value": "\ud800"}) == canonical.CANONICAL_ENCODE


def test_strict_loads_rejects_duplicate_nonfinite_invalid_utf8_and_wrong_input_types() -> None:
    assert canonical.FAILURE_CODES == {
        canonical.CANONICAL_TYPE,
        canonical.CANONICAL_UTF8,
        canonical.CANONICAL_DUPLICATE_KEY,
        canonical.CANONICAL_NONFINITE,
        canonical.CANONICAL_DECODE,
        canonical.CANONICAL_ENCODE,
        canonical.CANONICAL_BYTES_MISMATCH,
        canonical.CANONICAL_TRAILING_NEWLINE,
        canonical.CANONICAL_SCALAR_TYPE,
        canonical.CANONICAL_DOMAIN,
    }
    assert _error_code(canonical.strict_loads, bytearray(b"{}")) == canonical.CANONICAL_TYPE
    assert _error_code(canonical.strict_loads, b'{"a":1,"a":2}') == canonical.CANONICAL_DUPLICATE_KEY
    assert _error_code(canonical.strict_loads, b'{"a":NaN}') == canonical.CANONICAL_NONFINITE
    assert _error_code(canonical.strict_loads, b'{"a":1e400}') == canonical.CANONICAL_NONFINITE
    assert _error_code(canonical.strict_loads, b'"\xff"') == canonical.CANONICAL_UTF8
    assert _error_code(canonical.strict_loads, b'{') == canonical.CANONICAL_DECODE


def test_committed_positive_artifact_is_exact_owner_output() -> None:
    data = ARTIFACT.read_bytes()
    assert data == conformance.render_conformance_artifact()
    assert canonical.validate_canonical_bytes(data) == conformance.conformance_payload()
    assert tuple(vector["id"] for vector in conformance.POSITIVE_VECTORS) == (
        "chinese",
        "emoji",
        "combining",
        "ascii",
        "empty",
        "bool_int",
        "nested",
    )
    assert len(data) == 638
    assert hashlib.sha256(data).hexdigest() == ARTIFACT_SHA256
    assert data.count(b"\n") == 1
    assert "群聊自然表达".encode() in data
    assert "🙂".encode() in data and "🚀".encode() in data
    assert "é".encode() in data and "e\u0301".encode() in data


def test_all_owner_role_adapters_have_positive_byte_and_hash_parity() -> None:
    assert tuple(adapter.name for adapter in conformance.ADAPTERS) == (
        "canonical",
        "fixture",
        "evaluator",
        "selection",
        "final",
        "receipt",
        "failure",
        "result",
    )
    for vector in conformance.POSITIVE_VECTORS:
        value = vector["value"]
        expected_bytes = canonical.canonical_bytes(value)
        expected_hash = hashlib.sha256(expected_bytes).hexdigest()
        for adapter in conformance.ADAPTERS:
            assert adapter.bytes(value) == expected_bytes, adapter.name
            assert adapter.sha256(value) == expected_hash, adapter.name
            assert adapter.sha256(expected_bytes) == expected_hash, adapter.name
            assert adapter.validate(expected_bytes) == value, adapter.name


def test_every_role_adapter_delegates_to_the_canonical_owner(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, object]] = []

    def fake_bytes(value: object) -> bytes:
        calls.append(("bytes", value))
        return b"owner-bytes\n"

    def fake_sha256(value: object) -> str:
        calls.append(("sha256", value))
        return "a" * 64

    def fake_validate(value: object) -> canonical.JSONValue:
        calls.append(("validate", value))
        return {"owner": True}

    def fake_bool(value: object) -> bool:
        calls.append(("bool", value))
        return True

    def fake_int(value: object) -> int:
        calls.append(("int", value))
        return 7

    def fake_float(value: object) -> float:
        calls.append(("float", value))
        return 1.5

    monkeypatch.setattr(canonical, "canonical_bytes", fake_bytes)
    monkeypatch.setattr(canonical, "canonical_sha256", fake_sha256)
    monkeypatch.setattr(canonical, "validate_canonical_bytes", fake_validate)
    monkeypatch.setattr(canonical, "require_bool", fake_bool)
    monkeypatch.setattr(canonical, "require_int", fake_int)
    monkeypatch.setattr(canonical, "require_finite_float", fake_float)

    for adapter in conformance.ADAPTERS:
        assert adapter.bytes(adapter.name) == b"owner-bytes\n"
        assert adapter.sha256(adapter.name) == "a" * 64
        assert adapter.validate(adapter.name.encode()) == {"owner": True}
        assert adapter.require_bool(adapter.name) is True
        assert adapter.require_int(adapter.name) == 7
        assert adapter.require_float(adapter.name) == 1.5

    assert len(calls) == len(conformance.ADAPTERS) * 6


def test_all_owner_role_adapters_have_hostile_failure_code_parity() -> None:
    assert tuple(vector.identifier for vector in conformance.HOSTILE_BYTE_VECTORS) == (
        "duplicate_keys",
        "nan",
        "infinity",
        "negative_infinity",
        "overflow_float",
        "invalid_utf8",
        "escaped_chinese",
        "unsorted_keys",
        "spaced_separator",
        "leading_whitespace",
        "trailing_whitespace",
        "bom",
        "missing_newline",
        "multiple_newlines",
    )
    for vector in conformance.HOSTILE_BYTE_VECTORS:
        codes = {
            _error_code(adapter.validate, vector.data)
            for adapter in conformance.ADAPTERS
        }
        assert codes == {vector.expected_code}, vector.identifier


def test_bool_and_int_schema_confusion_fails_identically_across_adapters() -> None:
    assert tuple(vector.identifier for vector in conformance.HOSTILE_SCALAR_VECTORS) == (
        "bool_for_int",
        "int_for_bool_zero",
        "int_for_bool_one",
        "bool_for_float",
    )
    helpers = {
        "bool": lambda adapter, value: adapter.require_bool(value),
        "int": lambda adapter, value: adapter.require_int(value),
        "float": lambda adapter, value: adapter.require_float(value),
    }
    for vector in conformance.HOSTILE_SCALAR_VECTORS:
        codes = {
            _error_code(helpers[vector.helper], adapter, vector.value)
            for adapter in conformance.ADAPTERS
        }
        assert codes == {vector.expected_code}, vector.identifier

    assert canonical.require_bool(True) is True
    assert canonical.require_bool(False) is False
    assert canonical.require_int(0) == 0
    assert canonical.require_int(1) == 1
    assert canonical.require_finite_float(1.0) == 1.0
    assert canonical.require_string("value") == "value"


def test_domain_signatures_strip_signature_and_are_framed_and_verifiable() -> None:
    payload = {"schema": "invented-v2", "value": "群聊🙂"}
    first = canonical.domain_signature("fixture:v1", payload)
    with_stale_signature = {**payload, canonical.SIGNATURE_FIELD: "0" * 64}

    domain = b"fixture:v1"
    independent_frame = (
        b"qq-hermes\x00language-mechanics-v2\x00signature-v1\x00"
        + len(domain).to_bytes(2, "big")
        + domain
        + '{"schema":"invented-v2","value":"群聊🙂"}\n'.encode("utf-8")
    )
    assert first == hashlib.sha256(independent_frame).hexdigest()
    assert first == canonical.domain_signature("fixture:v1", with_stale_signature)
    assert first != canonical.domain_signature("result:v1", payload)
    signed = canonical.signed_payload("fixture:v1", with_stale_signature)
    assert signed[canonical.SIGNATURE_FIELD] == first
    assert canonical.verify_domain_signature("fixture:v1", signed)
    assert not canonical.verify_domain_signature("result:v1", signed)
    assert not canonical.verify_domain_signature(
        "fixture:v1",
        {**signed, "value": "tampered"},
    )
    other = canonical.signed_payload("fixture:v1", {"schema": "invented-v2", "value": "other"})
    assert not canonical.verify_domain_signature(
        "fixture:v1",
        {**signed, canonical.SIGNATURE_FIELD: other[canonical.SIGNATURE_FIELD]},
    )
    assert canonical.canonical_bytes(signed).endswith(b"\n")

    for domain in (b"fixture:v1", "", "Uppercase", "space value", "a" * 129):
        assert _error_code(canonical.domain_signature, domain, payload) == canonical.CANONICAL_DOMAIN
    assert _error_code(canonical.domain_signature, "fixture:v1", []) == canonical.CANONICAL_TYPE


def test_canonical_hash_rejects_noncanonical_bytes() -> None:
    data = canonical.canonical_bytes({"value": 1})
    assert canonical.canonical_sha256(data) == hashlib.sha256(data).hexdigest()
    assert canonical.canonical_sha256({"value": 1}) == hashlib.sha256(data).hexdigest()
    assert _error_code(canonical.canonical_sha256, b'{"value": 1}\n') == canonical.CANONICAL_BYTES_MISMATCH


def test_only_canonical_owner_may_own_v2_json_policy() -> None:
    canonical_path = ROOT / "qq_hermes_bridge/language_mechanics_v2_canonical.py"
    v2_modules = sorted(
        path
        for path in (ROOT / "qq_hermes_bridge").rglob("*.py")
        if "language_mechanics_v2" in path.as_posix()
    )
    assert canonical_path in v2_modules

    for path in v2_modules:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        if path == canonical_path:
            dump_calls = [
                node
                for node in ast.walk(tree)
                if isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "json"
                and node.func.attr == "dumps"
            ]
            load_calls = [
                node
                for node in ast.walk(tree)
                if isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "json"
                and node.func.attr == "loads"
            ]
            assert len(dump_calls) == 1
            assert len(load_calls) == 1
            assert len(dump_calls[0].args) == 1
            keywords = {keyword.arg: keyword.value for keyword in dump_calls[0].keywords}
            assert set(keywords) == {
                "ensure_ascii",
                "sort_keys",
                "separators",
                "allow_nan",
            }
            assert isinstance(keywords["ensure_ascii"], ast.Constant)
            assert keywords["ensure_ascii"].value is False
            assert isinstance(keywords["sort_keys"], ast.Constant)
            assert keywords["sort_keys"].value is True
            assert isinstance(keywords["separators"], ast.Tuple)
            assert [
                element.value
                for element in keywords["separators"].elts
                if isinstance(element, ast.Constant)
            ] == [",", ":"]
            assert isinstance(keywords["allow_nan"], ast.Constant)
            assert keywords["allow_nan"].value is False
            load_keywords = {
                keyword.arg: keyword.value for keyword in load_calls[0].keywords
            }
            assert len(load_calls[0].args) == 1
            assert set(load_keywords) == {"object_pairs_hook", "parse_constant"}
            assert isinstance(load_keywords["object_pairs_hook"], ast.Name)
            assert load_keywords["object_pairs_hook"].id == "_reject_duplicate_pairs"
            assert isinstance(load_keywords["parse_constant"], ast.Name)
            assert load_keywords["parse_constant"].id == "_reject_nonfinite_constant"
            continue

        forbidden_imports = []
        forbidden_calls = []
        forbidden_dynamic_imports = []
        forbidden_policy_keywords = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                forbidden_imports.extend(
                    alias.name
                    for alias in node.names
                    if alias.name.split(".", 1)[0]
                    in {"json", "orjson", "simplejson", "ujson"}
                    or alias.asname == "json"
                )
            if (
                isinstance(node, ast.ImportFrom)
                and node.module is not None
                and node.module.split(".", 1)[0]
                in {"json", "orjson", "simplejson", "ujson"}
            ):
                forbidden_imports.extend(alias.name for alias in node.names)
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id in {
                    "dumps",
                    "dump",
                    "loads",
                    "load",
                    "JSONDecoder",
                    "JSONEncoder",
                }:
                    forbidden_calls.append(node.func.id)
                if isinstance(node.func, ast.Attribute) and node.func.attr in {
                    "dumps",
                    "dump",
                    "loads",
                    "load",
                    "raw_decode",
                    "JSONDecoder",
                    "JSONEncoder",
                }:
                    forbidden_calls.append(node.func.attr)
                if (
                    isinstance(node.func, ast.Name)
                    and node.func.id == "__import__"
                    and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)
                    and node.args[0].value.split(".", 1)[0]
                    in {"json", "orjson", "simplejson", "ujson"}
                ):
                    forbidden_dynamic_imports.append("__import__")
                if (
                    isinstance(node.func, ast.Attribute)
                    and node.func.attr == "import_module"
                    and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)
                    and node.args[0].value.split(".", 1)[0]
                    in {"json", "orjson", "simplejson", "ujson"}
                ):
                    forbidden_dynamic_imports.append("import_module")
                if (
                    isinstance(node.func, ast.Name)
                    and node.func.id == "getattr"
                    and len(node.args) >= 2
                    and isinstance(node.args[1], ast.Constant)
                    and node.args[1].value
                    in {
                        "dumps",
                        "dump",
                        "loads",
                        "load",
                        "raw_decode",
                        "JSONDecoder",
                        "JSONEncoder",
                    }
                ):
                    forbidden_calls.append("getattr-json-policy")
                forbidden_policy_keywords.extend(
                    keyword.arg
                    for keyword in node.keywords
                    if keyword.arg in {"object_pairs_hook", "parse_constant"}
                )
        assert forbidden_imports == [], path.name
        assert forbidden_calls == [], path.name
        assert forbidden_dynamic_imports == [], path.name
        assert forbidden_policy_keywords == [], path.name
        assert "ensure_ascii" not in source
        assert "allow_nan" not in source
        assert "object_pairs_hook" not in source
        assert "parse_constant" not in source
        assert "unicodedata.normalize" not in source
        assert "def _canonical_bytes" not in source
        assert "def canonical_bytes" not in source
        assert "def strict_loads" not in source
