"""Invented canonical conformance vectors and owner-role adapters for v2."""

from __future__ import annotations

from dataclasses import dataclass

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical


CONFORMANCE_SCHEMA = "language-mechanics-v2-canonical-conformance-v1"
CONFORMANCE_ARTIFACT = "tests/fixtures/language_mechanics_v2_canonical_conformance.json"

POSITIVE_VECTORS: tuple[dict[str, object], ...] = (
    {
        "id": "chinese",
        "value": {"text": "群聊自然表达"},
    },
    {
        "id": "emoji",
        "value": {"values": ["🙂", "🚀", "文字🙂"]},
    },
    {
        "id": "combining",
        "value": {
            "decomposed": "e\u0301",
            "distinct": True,
            "precomposed": "é",
        },
    },
    {
        "id": "ascii",
        "value": {
            "alpha": "plain",
            "numbers": [-1, 0, 1, 1.5],
            "zeta": None,
        },
    },
    {
        "id": "empty",
        "value": {"empty_list": [], "empty_object": {}, "empty_string": "", "null": None},
    },
    {
        "id": "bool_int",
        "value": {"false": False, "one": 1, "true": True, "zero": 0},
    },
    {
        "id": "nested",
        "value": {
            "list": [{"beta": 2, "alpha": 1}, [True, None, "tail"]],
            "mapping": {"inner_b": {"z": 0, "a": 1}, "inner_a": "first"},
        },
    },
)


@dataclass(frozen=True, slots=True)
class HostileByteVector:
    identifier: str
    data: bytes
    expected_code: str


HOSTILE_BYTE_VECTORS: tuple[HostileByteVector, ...] = (
    HostileByteVector(
        "duplicate_keys",
        b'{"key":1,"key":2}\n',
        canonical.CANONICAL_DUPLICATE_KEY,
    ),
    HostileByteVector("nan", b'{"value":NaN}\n', canonical.CANONICAL_NONFINITE),
    HostileByteVector("infinity", b'{"value":Infinity}\n', canonical.CANONICAL_NONFINITE),
    HostileByteVector("negative_infinity", b'{"value":-Infinity}\n', canonical.CANONICAL_NONFINITE),
    HostileByteVector("overflow_float", b'{"value":1e400}\n', canonical.CANONICAL_NONFINITE),
    HostileByteVector("invalid_utf8", b'{"value":"\xff"}\n', canonical.CANONICAL_UTF8),
    HostileByteVector(
        "escaped_chinese",
        b'{"value":"\\u7fa4\\u804a\\u81ea\\u7136\\u8868\\u8fbe"}\n',
        canonical.CANONICAL_BYTES_MISMATCH,
    ),
    HostileByteVector("unsorted_keys", b'{"z":1,"a":2}\n', canonical.CANONICAL_BYTES_MISMATCH),
    HostileByteVector("spaced_separator", b'{"a": 1}\n', canonical.CANONICAL_BYTES_MISMATCH),
    HostileByteVector("leading_whitespace", b' {"a":1}\n', canonical.CANONICAL_BYTES_MISMATCH),
    HostileByteVector("trailing_whitespace", b'{"a":1} \n', canonical.CANONICAL_BYTES_MISMATCH),
    HostileByteVector("bom", b'\xef\xbb\xbf{"a":1}\n', canonical.CANONICAL_DECODE),
    HostileByteVector("missing_newline", b'{"a":1}', canonical.CANONICAL_TRAILING_NEWLINE),
    HostileByteVector("multiple_newlines", b'{"a":1}\n\n', canonical.CANONICAL_TRAILING_NEWLINE),
)


@dataclass(frozen=True, slots=True)
class ScalarTypeVector:
    identifier: str
    helper: str
    value: object
    expected_code: str = canonical.CANONICAL_SCALAR_TYPE


HOSTILE_SCALAR_VECTORS: tuple[ScalarTypeVector, ...] = (
    ScalarTypeVector("bool_for_int", "int", True),
    ScalarTypeVector("int_for_bool_zero", "bool", 0),
    ScalarTypeVector("int_for_bool_one", "bool", 1),
    ScalarTypeVector("bool_for_float", "float", False),
)


@dataclass(frozen=True, slots=True)
class CanonicalAdapter:
    """Named future-owner surface that delegates every operation to one owner."""

    name: str

    def bytes(self, value: object) -> bytes:
        return canonical.canonical_bytes(value)

    def sha256(self, value_or_bytes: object) -> str:
        return canonical.canonical_sha256(value_or_bytes)

    def validate(self, data: object) -> canonical.JSONValue:
        return canonical.validate_canonical_bytes(data)

    def require_bool(self, value: object) -> bool:
        return canonical.require_bool(value)

    def require_int(self, value: object) -> int:
        return canonical.require_int(value)

    def require_float(self, value: object) -> float:
        return canonical.require_finite_float(value)


ADAPTERS: tuple[CanonicalAdapter, ...] = tuple(
    CanonicalAdapter(name)
    for name in (
        "canonical",
        "fixture",
        "evaluator",
        "selection",
        "final",
        "receipt",
        "failure",
        "result",
    )
)


def conformance_payload() -> dict[str, object]:
    return {
        "schema": CONFORMANCE_SCHEMA,
        "vectors": [
            {"id": vector["id"], "value": vector["value"]}
            for vector in POSITIVE_VECTORS
        ],
    }


def render_conformance_artifact() -> bytes:
    return canonical.canonical_bytes(conformance_payload())


__all__ = [
    "ADAPTERS",
    "CONFORMANCE_ARTIFACT",
    "CONFORMANCE_SCHEMA",
    "CanonicalAdapter",
    "HOSTILE_BYTE_VECTORS",
    "HOSTILE_SCALAR_VECTORS",
    "HostileByteVector",
    "POSITIVE_VECTORS",
    "ScalarTypeVector",
    "conformance_payload",
    "render_conformance_artifact",
]
