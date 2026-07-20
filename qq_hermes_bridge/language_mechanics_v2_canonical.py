"""Single canonical JSON owner for the offline language-mechanics v2 lane.

This module is deliberately standard-library-only and has no runtime imports.
Every v2 research artifact owner must delegate canonical serialization, parsing,
hashing, and domain-separated signatures here instead of owning a local JSON
policy.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import math
import re
from typing import TypeAlias


JSONScalar: TypeAlias = str | int | float | bool | None
JSONValue: TypeAlias = JSONScalar | list["JSONValue"] | dict[str, "JSONValue"]

CANONICAL_TYPE = "canonical:type"
CANONICAL_UTF8 = "canonical:utf8"
CANONICAL_DUPLICATE_KEY = "canonical:duplicate_key"
CANONICAL_NONFINITE = "canonical:nonfinite"
CANONICAL_DECODE = "canonical:decode"
CANONICAL_ENCODE = "canonical:encode"
CANONICAL_BYTES_MISMATCH = "canonical:bytes_mismatch"
CANONICAL_TRAILING_NEWLINE = "canonical:trailing_newline"
CANONICAL_SCALAR_TYPE = "canonical:scalar_type"
CANONICAL_DOMAIN = "canonical:domain"

FAILURE_CODES = frozenset(
    {
        CANONICAL_TYPE,
        CANONICAL_UTF8,
        CANONICAL_DUPLICATE_KEY,
        CANONICAL_NONFINITE,
        CANONICAL_DECODE,
        CANONICAL_ENCODE,
        CANONICAL_BYTES_MISMATCH,
        CANONICAL_TRAILING_NEWLINE,
        CANONICAL_SCALAR_TYPE,
        CANONICAL_DOMAIN,
    }
)

SIGNATURE_FIELD = "replay_signature_sha256"
_DOMAIN_FRAME = b"qq-hermes\x00language-mechanics-v2\x00signature-v1\x00"
_DOMAIN_RE = re.compile(r"[a-z0-9][a-z0-9._:/-]{0,127}")
_SIGNATURE_FIELD_RE = re.compile(r"[a-z][a-z0-9_]{0,63}")
_SHA256_RE = re.compile(r"[0-9a-f]{64}")


class CanonicalError(ValueError):
    """Content-free canonical contract failure with one fixed error code."""

    __slots__ = ("code",)

    def __init__(self, code: str) -> None:
        if type(code) is not str or code not in FAILURE_CODES:
            code = CANONICAL_TYPE
        self.code = code
        super().__init__(code)


class _DuplicateKeyError(ValueError):
    pass


class _NonFiniteError(ValueError):
    pass


def _failure(code: str) -> CanonicalError:
    return CanonicalError(code)


def _validate_json_tree(value: object) -> None:
    """Reject non-JSON values, subclasses, conversion hooks, and cycles."""

    stack: list[tuple[object, bool]] = [(value, False)]
    active_container_ids: set[int] = set()

    while stack:
        item, leaving = stack.pop()
        item_type = type(item)

        if leaving:
            active_container_ids.remove(id(item))
            continue

        if item is None or item_type in {str, int, bool}:
            continue
        if item_type is float:
            if not math.isfinite(item):
                raise _failure(CANONICAL_NONFINITE)
            continue
        if item_type not in {dict, list}:
            raise _failure(CANONICAL_TYPE)

        identity = id(item)
        if identity in active_container_ids:
            raise _failure(CANONICAL_TYPE)
        active_container_ids.add(identity)
        stack.append((item, True))

        if item_type is list:
            for child in reversed(item):
                stack.append((child, False))
            continue

        pairs = list(item.items())
        for key, child in reversed(pairs):
            if type(key) is not str:
                raise _failure(CANONICAL_TYPE)
            stack.append((child, False))


def canonical_bytes(value: object) -> bytes:
    """Serialize an exact built-in JSON tree to the frozen v2 byte contract."""

    _validate_json_tree(value)
    failure_code: str | None = None
    try:
        rendered = json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        return rendered.encode("utf-8", errors="strict") + b"\n"
    except UnicodeEncodeError:
        failure_code = CANONICAL_ENCODE
    except (RecursionError, TypeError, ValueError):
        failure_code = CANONICAL_ENCODE
    assert failure_code is not None
    raise _failure(failure_code)


def _reject_duplicate_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateKeyError
        result[key] = value
    return result


def _reject_nonfinite_constant(_: str) -> object:
    raise _NonFiniteError


def strict_loads(data: object) -> JSONValue:
    """Strictly decode exact bytes while rejecting duplicate and nonfinite JSON."""

    if type(data) is not bytes:
        raise _failure(CANONICAL_TYPE)
    utf8_failure = False
    try:
        text = data.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        utf8_failure = True
        text = ""
    if utf8_failure:
        raise _failure(CANONICAL_UTF8)

    failure_code: str | None = None
    try:
        value = json.loads(
            text,
            object_pairs_hook=_reject_duplicate_pairs,
            parse_constant=_reject_nonfinite_constant,
        )
    except _DuplicateKeyError:
        failure_code = CANONICAL_DUPLICATE_KEY
    except _NonFiniteError:
        failure_code = CANONICAL_NONFINITE
    except (json.JSONDecodeError, RecursionError, TypeError, ValueError):
        failure_code = CANONICAL_DECODE
    if failure_code is not None:
        raise _failure(failure_code)

    _validate_json_tree(value)
    return value


def validate_canonical_bytes(data: object) -> JSONValue:
    """Decode and require exact replay under the frozen canonical contract."""

    if type(data) is not bytes:
        raise _failure(CANONICAL_TYPE)
    if not data.endswith(b"\n") or data.endswith(b"\n\n"):
        raise _failure(CANONICAL_TRAILING_NEWLINE)
    value = strict_loads(data)
    if canonical_bytes(value) != data:
        raise _failure(CANONICAL_BYTES_MISMATCH)
    return value


def canonical_sha256(value_or_bytes: object) -> str:
    """Hash a JSON value or already-canonical exact bytes."""

    if type(value_or_bytes) is bytes:
        data = value_or_bytes
        validate_canonical_bytes(data)
    else:
        data = canonical_bytes(value_or_bytes)
    return hashlib.sha256(data).hexdigest()


def require_bool(value: object) -> bool:
    if type(value) is not bool:
        raise _failure(CANONICAL_SCALAR_TYPE)
    return value


def require_int(value: object) -> int:
    if type(value) is not int:
        raise _failure(CANONICAL_SCALAR_TYPE)
    return value


def require_finite_float(value: object) -> float:
    if type(value) is not float or not math.isfinite(value):
        raise _failure(CANONICAL_SCALAR_TYPE)
    return value


def require_string(value: object) -> str:
    if type(value) is not str:
        raise _failure(CANONICAL_SCALAR_TYPE)
    return value


def _validate_domain(domain: object) -> bytes:
    if type(domain) is not str or _DOMAIN_RE.fullmatch(domain) is None:
        raise _failure(CANONICAL_DOMAIN)
    return domain.encode("ascii", errors="strict")


def _validate_signature_field(signature_field: object) -> str:
    if (
        type(signature_field) is not str
        or _SIGNATURE_FIELD_RE.fullmatch(signature_field) is None
    ):
        raise _failure(CANONICAL_DOMAIN)
    return signature_field


def unsigned_payload(
    payload: object,
    *,
    signature_field: str = SIGNATURE_FIELD,
) -> dict[str, JSONValue]:
    """Return an exact-dict payload with its configured signature field removed."""

    if type(payload) is not dict:
        raise _failure(CANONICAL_TYPE)
    field = _validate_signature_field(signature_field)
    _validate_json_tree(payload)
    return {key: value for key, value in payload.items() if key != field}


def domain_signature(
    domain: object,
    payload: object,
    *,
    signature_field: str = SIGNATURE_FIELD,
) -> str:
    """Hash unsigned canonical bytes inside an unambiguous v2 domain frame."""

    domain_bytes = _validate_domain(domain)
    unsigned = unsigned_payload(payload, signature_field=signature_field)
    framed = (
        _DOMAIN_FRAME
        + len(domain_bytes).to_bytes(2, "big")
        + domain_bytes
        + canonical_bytes(unsigned)
    )
    return hashlib.sha256(framed).hexdigest()


def signed_payload(
    domain: object,
    payload: object,
    *,
    signature_field: str = SIGNATURE_FIELD,
) -> dict[str, JSONValue]:
    """Return a new exact dict containing its v2 domain-separated signature."""

    field = _validate_signature_field(signature_field)
    unsigned = unsigned_payload(payload, signature_field=field)
    return {
        **unsigned,
        field: domain_signature(domain, unsigned, signature_field=field),
    }


def verify_domain_signature(
    domain: object,
    payload: object,
    *,
    signature_field: str = SIGNATURE_FIELD,
) -> bool:
    """Return false for malformed or mismatched signed payloads without content."""

    try:
        field = _validate_signature_field(signature_field)
        if type(payload) is not dict:
            return False
        signature = payload.get(field)
        if type(signature) is not str or _SHA256_RE.fullmatch(signature) is None:
            return False
        expected = domain_signature(domain, payload, signature_field=field)
        return hmac.compare_digest(signature, expected)
    except CanonicalError:
        return False


__all__ = [
    "CANONICAL_BYTES_MISMATCH",
    "CANONICAL_DECODE",
    "CANONICAL_DOMAIN",
    "CANONICAL_DUPLICATE_KEY",
    "CANONICAL_ENCODE",
    "CANONICAL_NONFINITE",
    "CANONICAL_SCALAR_TYPE",
    "CANONICAL_TRAILING_NEWLINE",
    "CANONICAL_TYPE",
    "CANONICAL_UTF8",
    "CanonicalError",
    "FAILURE_CODES",
    "JSONScalar",
    "JSONValue",
    "SIGNATURE_FIELD",
    "canonical_bytes",
    "canonical_sha256",
    "domain_signature",
    "require_bool",
    "require_finite_float",
    "require_int",
    "require_string",
    "signed_payload",
    "strict_loads",
    "unsigned_payload",
    "validate_canonical_bytes",
    "verify_domain_signature",
]
