import ast
import inspect

import pytest

import qq_hermes_bridge.language_mechanics_v4_frozen_test_provenance_extractor as owner


class _DictSubclass(dict):
    pass


class _StringSubclass(str):
    pass


def _metadata():
    return {
        "schema": "phase-17g11-v2-pure-extractor-metadata-attestation-v1",
        "schema_version": 1,
        "protocol_identifier": "phase-17g11-terminal-artifact-verification-v2",
        "g11j_decision_commit": "0c801dca4740e55fd11579d7e4293d47e7e35ee8",
        "g11k_independent_check_commit": "15fb418e23e93651e0b28d2f8264671fec64f6a4",
        "g11l_anchor_commit": "e9b6d174b1c9f9c66132a93dc5c397440f4f8a43",
        "evaluator_test_blob": "f4b3ac449c9a204544441c1f76004c8d2287bc9c",
        "publisher_test_blob": "cae6de0a9ff6c910e2443cf00f9dc178b53493a8",
    }


def _study_bind(root="study"):
    return [
        f'assert {root}["schema"] == "language-mechanics-v4-study-result-v1"',
    ]


def _receipt_bind(root, event=None):
    lines = [
        f'assert {root}["schema"] == "language-mechanics-v4-development-receipt-event-v1"',
    ]
    if event is not None:
        lines.append(f'assert {root}["event"] == "{event}"')
    return lines


def _failure_bind(root="failure"):
    return [
        f'assert {root}["schema"] == "language-mechanics-v4-development-failure-v1"',
    ]


def _complete_lines(use_names=False, schema_name_binding=False):
    lines = []
    if schema_name_binding:
        lines.extend(
            [
                'STUDY_SCHEMA = "language-mechanics-v4-study-result-v1"',
                'assert study["schema"] == STUDY_SCHEMA',
            ]
        )
    else:
        lines.extend(_study_bind())
    lines.extend(_receipt_bind("receipt"))
    lines.extend(_failure_bind())
    lines.extend(_receipt_bind("attempt", "attempt_started"))
    lines.extend(_receipt_bind("intent", "result_intent"))
    claims = [
        ('study["schema_version"]', "1"),
        ('receipt["schema_version"]', "1"),
        ('failure["schema_version"]', "1"),
        ('attempt["details"]["requested_mode"]', '"fresh"'),
        ('attempt["details"]["requested_flags"]', '{"force": False, "dry": True}'),
        ('attempt["details"]["initial_target_absence"]', "True"),
        ('intent["details"]["requested_mode"]', '"fresh"'),
        ('intent["details"]["requested_flags"]', '["one", "two"]'),
        (
            'study["condition_metrics"]',
            '{"alpha": [True, 1, -0.0, +2.5], "nested": {"leaf": "PRIVATE_LEAF_A"}}',
        ),
        ('study["typed_support"]', '{"supported": (1, "PRIVATE_LEAF_B")}'),
        ('study["contrasts"]', '{"delta": -3, "flags": {False, True}}'),
        ('study["bootstrap"]', '{"draws": [1, 2], "ok": True}'),
        ('study["leave_one_group_out"]', '{"groups": ("g1", "g2")}'),
        ('study["negative_controls"]', '{"rates": {1, 2, 3}}'),
        ('study["silence"]', '{"count": 0, "enabled": False}'),
        (
            'study["schedules"]',
            '{"length_band_order": ["short", "long"], "inventory_validation": True, "schedule_validation": {"count": 2}}',
        ),
        ('study["aggregate_symmetry_fingerprint"]["preimage"]', '["a", "b"]'),
        ('study["aggregate_symmetry_fingerprint"]["comparison"]', '"lowercase-64"'),
        ('study["audit"]["aggregate_section_order"]', '["condition_metrics", "schedules"]'),
        ('study["audit"]["section_canonical_preimage"]', '{"domain": "v1", "parts": [1, 2]}'),
        ('study["audit"]["sha256_framing_domain"]', '"domain-v1"'),
        ('study["audit"]["lowercase_64_comparison"]', 'True'),
        ('study["audit"]["root_section_hash_relationship"]', '{"root": "sections"}'),
        ('study["schedules"]["length_band_order"]', '["short", "long"]'),
        ('study["schedules"]["inventory_validation"]', 'True'),
        ('study["schedules"]["schedule_validation"]', '{"count": 2}'),
    ]
    for index, (actual, expected) in enumerate(claims):
        if use_names:
            name = f"EXPECTED_{index}"
            lines.append(f"{name} = {expected}")
            lines.append(f"assert {actual} == {name}")
        else:
            lines.append(f"assert {actual} == {expected}")
    return lines


def _source(lines):
    return ("\n".join(lines) + "\n").encode("utf-8")


def _complete_source(use_names=False, schema_name_binding=False):
    return _source(_complete_lines(use_names, schema_name_binding))


def _extract(evaluator=b"", publisher=b""):
    return owner.extract_frozen_test_provenance(evaluator, publisher, _metadata())


def _first_claim(expression, prelude=()):
    return _source(
        list(prelude)
        + _study_bind()
        + [f'assert study["schema_version"] == ({expression})']
    )


def _wide_expression(kind, count):
    if kind == "call_args":
        return "factory(" + ",".join("0" for _ in range(count)) + ")"
    if kind == "call_keywords":
        return "factory(" + ",".join(f"key{index}=0" for index in range(count)) + ")"
    if kind == "bool_values":
        return " or ".join("True" for _ in range(count))
    if kind == "compare_values":
        return "0" + " < 0" * count
    if kind == "listcomp_generators":
        return "[0 " + " ".join(f"for item{index} in values" for index in range(count)) + "]"
    if kind == "listcomp_ifs":
        return "[0 for item in values " + " ".join("if True" for _ in range(count)) + "]"
    if kind == "generator_generators":
        return "(0 " + " ".join(f"for item{index} in values" for index in range(count)) + ")"
    return "(0 for item in values " + " ".join("if True" for _ in range(count)) + ")"


def _contains(value, needle):
    if type(value) is str:
        return value == needle
    if type(value) is list:
        return any(_contains(item, needle) for item in value)
    if type(value) is dict:
        return any(_contains(key, needle) or _contains(item, needle) for key, item in value.items())
    return False


def test_complete_direct_literal_path_has_exact_root_groups_and_projection():
    result = _extract(_complete_source())
    assert tuple(result) == (
        "schema",
        "schema_version",
        "status",
        "terminal_code",
        "failed_group",
        "classification",
        "protocol_identifier",
        "metadata_attestation",
        "group_order",
        "groups",
        "zero_counts",
        "false_claims",
    )
    assert result["terminal_code"] == "G11L_EXTRACTION_PASSED"
    assert result["failed_group"] is None
    assert result["classification"] == "complete"
    assert list(result["groups"]) == result["group_order"]
    for record in result["groups"].values():
        assert tuple(record) == (
            "authoritative_role",
            "authoritative_blob",
            "builtin_type_contract",
            "field_key_order_contract",
            "literal_value_contract",
            "ast_provenance_categories",
            "classification",
            "coverage",
        )
        assert record["classification"] == "complete"
        assert record["coverage"] == "complete"
        assert record["ast_provenance_categories"] == ["literal_assertion"]
    nested = result["groups"]["nested_aggregate_schema_contracts"]
    assert not _contains(nested, "PRIVATE_LEAF_A")
    assert not _contains(nested, "PRIVATE_LEAF_B")
    receipt = result["groups"]["receipt_serialized_contracts"]
    assert _contains(receipt, "fresh")
    types = nested["builtin_type_contract"]["condition_metrics"]
    assert types[0] == {"path": [], "builtin_type": "dict"}
    assert any(item["builtin_type"] == "float" for item in types)
    assert all(type(value) is int and value == 0 for value in result["zero_counts"].values())
    assert all(type(value) is bool and value is False for value in result["false_claims"].values())


def test_complete_same_blob_names_and_scalar_name_root_binding():
    result = _extract(_complete_source(use_names=True, schema_name_binding=True))
    assert result["terminal_code"] == "G11L_EXTRACTION_PASSED"
    for record in result["groups"].values():
        assert record["ast_provenance_categories"] == ["same_blob_literal_name"]


def test_mixed_direct_and_name_claims_have_exact_category_order():
    lines = _complete_lines()
    index = lines.index('assert study["schema_version"] == 1')
    lines[index:index + 1] = [
        "EXPECTED_VERSION = 1",
        'assert study["schema_version"] == EXPECTED_VERSION',
    ]
    result = _extract(_source(lines))
    assert result["terminal_code"] == "G11L_EXTRACTION_PASSED"
    assert result["groups"]["schema_version_contracts"]["ast_provenance_categories"] == [
        "literal_assertion",
        "same_blob_literal_name",
    ]


def test_matching_dual_blob_claims_use_both_authority():
    source = _complete_source()
    result = _extract(source, source)
    assert result["terminal_code"] == "G11L_EXTRACTION_PASSED"
    for record in result["groups"].values():
        assert record["authoritative_role"] == "both"
        assert record["authoritative_blob"] == [
            _metadata()["evaluator_test_blob"],
            _metadata()["publisher_test_blob"],
        ]


def test_literal_tags_signed_zero_key_order_and_shared_schedule_projection():
    result = _extract(_complete_source())
    nested = result["groups"]["nested_aggregate_schema_contracts"]
    exact = result["groups"]["schedules_serialized_contracts"]
    condition = nested["literal_value_contract"]["condition_metrics"]
    assert condition["entries"][0]["key"]["value"] == "alpha"
    scalar_types = condition["entries"][0]["value"]["items"]
    assert [item["builtin_type"] for item in scalar_types] == ["bool", "int", "float", "float"]
    schedule_exact = exact["literal_value_contract"]["schedules"]
    schedule_schema = nested["literal_value_contract"]["schedules"]
    assert _contains(schedule_exact, "short")
    assert not _contains(schedule_schema, "short")
    assert _contains(schedule_schema, "str")


def test_nested_projection_preserves_composite_tuple_key_and_redacts_non_key_values():
    original = b'{"alpha": [True, 1, -0.0, +2.5], "nested": {"leaf": "PRIVATE_LEAF_A"}}'
    replacement = (
        b'{(1, ("nested-key", -0.0)): {"payload": ("RAW_TUPLE", ["RAW_LIST"], {"RAW_SET"})}, '
        b'"alpha": [True, 1, -0.0, +2.5], "nested": {"leaf": "PRIVATE_LEAF_A"}}'
    )
    result = _extract(_complete_source().replace(original, replacement))
    assert result["terminal_code"] == "G11L_EXTRACTION_PASSED"
    projected = result["groups"]["nested_aggregate_schema_contracts"]["literal_value_contract"]
    condition = projected["condition_metrics"]
    tuple_key = condition["entries"][0]["key"]
    assert tuple_key["kind"] == "sequence"
    assert tuple_key["builtin_type"] == "tuple"
    assert tuple_key["items"][0]["value"] == 1
    nested_key = tuple_key["items"][1]
    assert nested_key["items"][0]["value"] == "nested-key"
    assert nested_key["items"][1] == {
        "kind": "scalar",
        "builtin_type": "float",
        "value_hex": "-0x0.0p+0",
    }
    assert not _contains(condition, "RAW_TUPLE")
    assert not _contains(condition, "RAW_LIST")
    assert not _contains(condition, "RAW_SET")
    payload = condition["entries"][0]["value"]["entries"][0]["value"]
    assert payload["items"][0] == {"kind": "scalar_type", "builtin_type": "str"}
    assert owner._sanitize_public_result(result) == result


@pytest.mark.parametrize(
    ("evaluator", "publisher", "metadata", "failed"),
    [
        (bytearray(), b"", _metadata(), "evaluator_blob"),
        (b"", bytearray(), _metadata(), "publisher_blob"),
        (b"", b"", _DictSubclass(), "metadata_attestation"),
    ],
)
def test_exact_argument_types_fail_in_parameter_order(evaluator, publisher, metadata, failed):
    result = owner.extract_frozen_test_provenance(evaluator, publisher, metadata)
    assert result["terminal_code"] == "G11L_EXTRACTION_FAILED:argument_type"
    assert result["failed_group"] == failed
    assert result["metadata_attestation"] is None
    assert all(item["classification"] == "not_evaluated" for item in result["groups"].values())


def test_public_api_is_positional_only_and_body_calls_do_not_raise():
    signature = inspect.signature(owner.extract_frozen_test_provenance)
    assert [parameter.kind for parameter in signature.parameters.values()] == [
        inspect.Parameter.POSITIONAL_ONLY,
        inspect.Parameter.POSITIONAL_ONLY,
        inspect.Parameter.POSITIONAL_ONLY,
    ]
    with pytest.raises(TypeError):
        owner.extract_frozen_test_provenance(
            evaluator_blob=b"", publisher_blob=b"", metadata_attestation=_metadata()
        )


@pytest.mark.parametrize("mutation", ["missing", "extra", "order", "type", "value"])
def test_metadata_identity_mutations_fail_before_parse(monkeypatch, mutation):
    metadata = _metadata()
    if mutation == "missing":
        metadata.pop("publisher_test_blob")
    elif mutation == "extra":
        metadata["extra"] = "x"
    elif mutation == "order":
        metadata = {key: metadata[key] for key in reversed(tuple(metadata))}
    elif mutation == "type":
        metadata["schema_version"] = True
    else:
        metadata["g11l_anchor_commit"] = "1" * 40
    called = []

    def forbidden(_):
        called.append(True)
        raise AssertionError("parse must not run")

    monkeypatch.setattr(owner, "_decode_and_parse_evaluator", forbidden)
    result = owner.extract_frozen_test_provenance(b"", b"", metadata)
    assert result["terminal_code"] == "G11L_EXTRACTION_FAILED:metadata_identity"
    assert result["metadata_attestation"] is None
    assert called == []


def test_metadata_subclassed_key_and_value_fail_closed():
    metadata = _metadata()
    subclass_key = {}
    for key, value in metadata.items():
        subclass_key[_StringSubclass(key) if key == "schema" else key] = value
    first = owner.extract_frozen_test_provenance(b"", b"", subclass_key)
    assert first["terminal_code"] == "G11L_EXTRACTION_FAILED:metadata_identity"
    subclass_value = _metadata()
    subclass_value["schema"] = _StringSubclass(subclass_value["schema"])
    second = owner.extract_frozen_test_provenance(b"", b"", subclass_value)
    assert second["terminal_code"] == "G11L_EXTRACTION_FAILED:metadata_identity"


def test_syntax_precedence_and_parse_once(monkeypatch):
    original_evaluator = owner._decode_and_parse_evaluator
    original_publisher = owner._decode_and_parse_publisher
    calls = []

    def evaluator(blob):
        calls.append("e")
        return original_evaluator(blob)

    def publisher(blob):
        calls.append("p")
        return original_publisher(blob)

    monkeypatch.setattr(owner, "_decode_and_parse_evaluator", evaluator)
    monkeypatch.setattr(owner, "_decode_and_parse_publisher", publisher)
    first = owner.extract_frozen_test_provenance(b"\xff", b"", _metadata())
    assert first["terminal_code"] == "G11L_EXTRACTION_FAILED:evaluator_blob_syntax"
    assert calls == ["e"]
    calls.clear()
    second = owner.extract_frozen_test_provenance(b"", b"assert", _metadata())
    assert second["terminal_code"] == "G11L_EXTRACTION_FAILED:publisher_blob_syntax"
    assert calls == ["e", "p"]


def test_missing_partial_and_five_group_first_failure():
    missing = _extract()
    assert missing["failed_group"] == "schema_version_contracts"
    assert missing["classification"] == "missing"
    partial = _extract(_first_claim("1"))
    assert partial["failed_group"] == "schema_version_contracts"
    assert partial["classification"] == "partial"
    assert partial["groups"]["schema_version_contracts"]["coverage"] == "incomplete"


@pytest.mark.parametrize(
    ("expression", "classification", "category"),
    [
        ("factory()", "runtime_dependent", "literal_assertion"),
        ("(lambda: 1)", "runtime_dependent", "literal_assertion"),
        ("[x for x in xs]", "runtime_dependent", "literal_assertion"),
        ("value.attr", "runtime_dependent", "literal_assertion"),
        ("value[0]", "runtime_dependent", "literal_assertion"),
        ("1 + 2", "derived", "literal_assertion"),
        ("1 or 2", "derived", "literal_assertion"),
        ("1 if True else 2", "derived", "literal_assertion"),
        ('f"plain"', "derived", "literal_assertion"),
        ("~1", "derived", "literal_assertion"),
        ("-True", "derived", "literal_assertion"),
        ("b'bytes'", "derived", "literal_assertion"),
        ("1e1000", "derived", "literal_assertion"),
        ("{[1]}", "derived", "literal_assertion"),
        ("{1: 'a', 1: 'b'}", "conflicting", "literal_assertion"),
    ],
)
def test_exhaustive_direct_expression_families(expression, classification, category):
    result = _extract(_first_claim(expression))
    record = result["groups"]["schema_version_contracts"]
    assert result["classification"] == classification
    assert record["classification"] == classification
    assert record["coverage"] == "incomplete"
    assert record["ast_provenance_categories"] == [category]


@pytest.mark.parametrize(
    "expression",
    [
        "factory(value={1: 'a', 1: 'b'})",
        "(lambda value={1: 'a', 1: 'b'}: 0)",
        "[item for item in ({1: 'a', 1: 'b'},)]",
    ],
)
def test_recursive_conflict_in_keyword_default_and_comprehension_wins(expression):
    result = _extract(_first_claim(expression))
    assert result["classification"] == "conflicting"


@pytest.mark.parametrize(
    ("prelude", "expected"),
    [
        ((), "runtime_dependent"),
        (("LATER = 1",), "runtime_dependent"),
        (("VALUE = 1", "VALUE = 2"), "runtime_dependent"),
        (("VALUE = 1 + 2",), "derived"),
        (("VALUE = factory()",), "runtime_dependent"),
        (("VALUE = source.attr",), "runtime_dependent"),
        (("VALUE = {1: 'a', 1: 'b'}",), "conflicting"),
    ],
)
def test_whole_side_name_state_matrix(prelude, expected):
    lines = list(prelude) + _study_bind()
    if prelude == ("LATER = 1",):
        lines = _study_bind() + ['assert study["schema_version"] == LATER', "LATER = 1"]
    else:
        lines.append('assert study["schema_version"] == VALUE')
    result = _extract(_source(lines))
    record = result["groups"]["schema_version_contracts"]
    assert result["classification"] == expected
    assert record["ast_provenance_categories"] == []


def test_nested_name_is_terminal_and_never_substituted():
    lines = ["VALUE = 1"] + _study_bind() + ['assert study["schema_version"] == [VALUE]']
    result = _extract(_source(lines))
    record = result["groups"]["schema_version_contracts"]
    assert result["classification"] == "runtime_dependent"
    assert record["ast_provenance_categories"] == ["literal_assertion"]


def test_imported_nested_name_preserves_source_referenced_state():
    direct = _extract(_first_claim("source.attr", ("import source",)))
    assert direct["classification"] == "source_referenced"
    bound = _source(
        ["import source", "VALUE = source.attr"]
        + _study_bind()
        + ['assert study["schema_version"] == VALUE']
    )
    result = _extract(bound)
    assert result["classification"] == "source_referenced"
    assert result["groups"]["schema_version_contracts"]["ast_provenance_categories"] == []


@pytest.mark.parametrize(
    ("prelude", "classification"),
    [
        (("import package.child as VALUE",), "source_referenced"),
        (("from package import VALUE",), "source_referenced"),
        (("import package.child",), "runtime_dependent"),
        (("import VALUE", "import VALUE"), "runtime_dependent"),
        (("from package import *",), "runtime_dependent"),
        (("if flag:", "    import VALUE"), "runtime_dependent"),
        (("import VALUE", "VALUE = 1"), "runtime_dependent"),
    ],
)
def test_import_header_projection_competition_and_star(prelude, classification):
    lines = list(prelude) + _study_bind() + ['assert study["schema_version"] == VALUE']
    result = _extract(_source(lines))
    assert result["classification"] == classification
    assert result["groups"]["schema_version_contracts"]["ast_provenance_categories"] == []


@pytest.mark.parametrize(
    "import_line",
    [
        "import package.child",
        "import package.child as package",
        "from package import package",
        "from .package import package",
        "from ..package import package as package",
    ],
)
def test_exact_import_alias_projection_positive_forms(import_line):
    source = _source(
        [import_line]
        + _study_bind()
        + ['assert study["schema_version"] == package']
    )
    assert _extract(source)["classification"] == "source_referenced"


def test_later_import_is_runtime_but_later_star_does_not_veto_earlier_import():
    later_import = _source(
        _study_bind()
        + ['assert study["schema_version"] == VALUE', "import VALUE"]
    )
    assert _extract(later_import)["classification"] == "runtime_dependent"
    later_star = _source(
        ["import VALUE"]
        + _study_bind()
        + ['assert study["schema_version"] == VALUE', "from package import *"]
    )
    assert _extract(later_star)["classification"] == "source_referenced"


def test_expression_local_headers_do_not_compete_and_names_are_runtime():
    outer = _source(
        ["import VALUE", "unused = lambda VALUE: VALUE"]
        + _study_bind()
        + ['assert study["schema_version"] == VALUE']
    )
    assert _extract(outer)["classification"] == "source_referenced"
    local_namedexpr = _source(
        ["import VALUE", "unused = lambda: (VALUE := 1)"]
        + _study_bind()
        + ['assert study["schema_version"] == VALUE']
    )
    assert _extract(local_namedexpr)["classification"] == "source_referenced"
    direct_local = _first_claim("(lambda VALUE=1: VALUE)")
    result = _extract(direct_local)
    assert result["classification"] == "runtime_dependent"
    assert result["groups"]["schema_version_contracts"]["ast_provenance_categories"] == [
        "literal_assertion"
    ]


def test_outer_namedexpr_competes_even_when_value_is_expression_local():
    source = _source(
        ["import VALUE", "unused = (VALUE := (lambda: 1))"]
        + _study_bind()
        + ['assert study["schema_version"] == VALUE']
    )
    assert _extract(source)["classification"] == "runtime_dependent"


def test_later_outer_namedexpr_competes_but_later_local_namedexpr_does_not():
    outer = _source(
        ["import VALUE"]
        + _study_bind()
        + ['assert study["schema_version"] == VALUE', "unused = (VALUE := 1)"]
    )
    assert _extract(outer)["classification"] == "runtime_dependent"
    local = _source(
        ["import VALUE"]
        + _study_bind()
        + ['assert study["schema_version"] == VALUE', "unused = lambda: (VALUE := 1)"]
    )
    assert _extract(local)["classification"] == "source_referenced"


@pytest.mark.parametrize(
    "header_statement",
    [
        "@((N := decorator))\ndef function():\n    pass",
        "def function(arg=(N := 1)):\n    pass",
        "def function(*, arg=(N := 1)):\n    pass",
        "def function(arg: (N := Type), /):\n    pass",
        "def function(arg: (N := Type)):\n    pass",
        "def function(*arg: (N := Type)):\n    pass",
        "def function(*, arg: (N := Type)):\n    pass",
        "def function(**arg: (N := Type)):\n    pass",
        "def function() -> (N := Type):\n    pass",
        "async def function(arg=(N := 1)):\n    pass",
        "@((N := decorator))\nclass Example:\n    pass",
        "class Example((N := Base)):\n    pass",
        "class Example(metaclass=(N := Meta)):\n    pass",
    ],
)
def test_function_and_class_header_namedexpr_targets_compete(header_statement):
    source = _source(
        ["import N", header_statement]
        + _study_bind()
        + ['assert study["schema_version"] == N']
    )
    assert _extract(source)["classification"] == "runtime_dependent"


def test_later_function_header_target_still_competes_by_full_scope_scan():
    source = _source(
        ["import N"]
        + _study_bind()
        + [
            'assert study["schema_version"] == N',
            "def later(arg=(N := 1)):\n    pass",
        ]
    )
    assert _extract(source)["classification"] == "runtime_dependent"


@pytest.mark.parametrize(
    "header_statement",
    [
        "def function(arg=(lambda: (N := 1))):\n    pass",
        "class Example([(N := 1) for item in ()]):\n    pass",
    ],
)
def test_expression_local_namedexpr_in_headers_does_not_compete_with_sibling_import(header_statement):
    source = _source(
        ["import N", header_statement]
        + _study_bind()
        + ['assert study["schema_version"] == N']
    )
    assert _extract(source)["classification"] == "source_referenced"


@pytest.mark.parametrize(
    "expression",
    [
        "(lambda VALUE=outer: VALUE)",
        "[VALUE for VALUE in outer if VALUE]",
        "{VALUE for VALUE in outer if VALUE}",
        "{VALUE: VALUE for VALUE in outer if VALUE}",
        "(VALUE for VALUE in outer if VALUE)",
    ],
)
def test_expression_local_all_name_positions_skip_import_header(monkeypatch, expression):
    calls = []
    original = owner._import_header_state

    def observed(*args):
        calls.append(args)
        return original(*args)

    monkeypatch.setattr(owner, "_import_header_state", observed)
    result = _extract(_first_claim(expression, ("import VALUE", "import outer")))
    assert result["classification"] == "runtime_dependent"
    assert calls == []


@pytest.mark.parametrize(
    "binding_statement",
    [
        "for VALUE in []:\n    pass",
        "with manager() as VALUE:\n    pass",
        "try:\n    pass\nexcept Error as VALUE:\n    pass",
        "match subject:\n    case VALUE:\n        pass",
    ],
)
def test_retained_scope_control_binding_headers_compete(binding_statement):
    source = _source(
        ["import VALUE", binding_statement]
        + _study_bind()
        + ['assert study["schema_version"] == VALUE']
    )
    assert _extract(source)["classification"] == "runtime_dependent"


def test_function_parameter_scope_is_owned_only_by_function_body():
    source = _source(
        [
            "import VALUE",
            'assert outer["schema"] == "language-mechanics-v4-study-result-v1"',
            'assert outer["schema_version"] == VALUE',
            "def inner(VALUE):",
            '    assert local["schema"] == "language-mechanics-v4-study-result-v1"',
            '    assert local["schema_version"] == VALUE',
        ]
    )
    result = _extract(source)
    assert result["classification"] == "runtime_dependent"
    record = result["groups"]["schema_version_contracts"]
    assert record["coverage"] == "incomplete"


def test_literal_leakage_named_key_is_allowed_inside_schema_projection():
    source = _complete_source().replace(b'"leaf": "PRIVATE_LEAF_A"', b'"secret": "PRIVATE_LEAF_A"')
    result = _extract(source)
    assert result["terminal_code"] == "G11L_EXTRACTION_PASSED"
    nested = result["groups"]["nested_aggregate_schema_contracts"]
    assert _contains(nested, "secret")
    assert not _contains(nested, "PRIVATE_LEAF_A")


def test_envelope_rejections_are_ignored_and_do_not_cover():
    lines = _study_bind() + [
        'assert study["schema_version"] != 1',
        'assert study["schema_version"] == other["value"]',
        'assert len(study["schema_version"]) == 1',
        'assert study["schema_version"]["deeper"] == 1',
        'assert 1 == 1',
    ]
    result = _extract(_source(lines))
    assert result["classification"] == "missing"
    assert result["groups"]["schema_version_contracts"]["coverage"] == "absent"


def test_bare_record_assignment_and_assignment_only_root_do_not_create_evidence():
    source = _source(
        [
            'record = {"schema": "language-mechanics-v4-study-result-v1", "schema_version": 1}',
            'root_schema = "language-mechanics-v4-study-result-v1"',
            'assert root["schema_version"] == 1',
        ]
    )
    result = _extract(source)
    assert result["classification"] == "missing"
    assert result["groups"]["schema_version_contracts"]["coverage"] == "absent"


def test_unbound_and_later_bound_large_graph_is_ignored_but_bound_is_sanitized():
    huge = "x" * 1025
    unbound = _source([f'assert root["schema_version"] == "{huge}"'])
    assert _extract(unbound)["classification"] == "missing"
    later = _source(
        [
            f'assert root["schema_version"] == "{huge}"',
            'assert root["schema"] == "language-mechanics-v4-study-result-v1"',
        ]
    )
    assert _extract(later)["classification"] == "missing"
    bound = _source(
        _study_bind("root") + [f'assert root["schema_version"] == "{huge}"']
    )
    result = _extract(bound)
    assert result["terminal_code"] == "G11L_EXTRACTION_FAILED:sanitization"
    assert all(item["classification"] == "not_evaluated" for item in result["groups"].values())


@pytest.mark.parametrize(
    "expression",
    [
        str(1 << 300),
        repr("line\nbreak"),
        repr("https://invented.invalid"),
        "[" * 33 + "0" + "]" * 33,
        "[" + ",".join("0" for _ in range(2049)) + "]",
    ],
)
def test_bound_candidate_graph_limit_families_sanitize(expression):
    result = _extract(_first_claim(expression))
    assert result["terminal_code"] == "G11L_EXTRACTION_FAILED:sanitization"
    assert all(item["classification"] == "not_evaluated" for item in result["groups"].values())


def test_combined_candidate_node_limit_sanitizes():
    expected = "[" + ",".join("0" for _ in range(2000)) + "]"
    lines = _study_bind()
    for _ in range(11):
        lines.append(f'assert study["schema_version"] == {expected}')
    result = _extract(_source(lines))
    assert result["terminal_code"] == "G11L_EXTRACTION_FAILED:sanitization"


@pytest.mark.parametrize(
    ("kind", "semantic"),
    [
        ("call_args", "runtime_dependent"),
        ("call_keywords", "runtime_dependent"),
        ("bool_values", "derived"),
        ("compare_values", "derived"),
        ("listcomp_generators", "runtime_dependent"),
        ("listcomp_ifs", "runtime_dependent"),
        ("generator_generators", "runtime_dependent"),
        ("generator_ifs", "runtime_dependent"),
    ],
)
def test_every_candidate_ast_list_field_accepts_2048_items(kind, semantic):
    result = _extract(_first_claim(_wide_expression(kind, 2048)))
    assert result["classification"] == semantic
    assert result["terminal_code"] == "G11L_EXTRACTION_FAILED:" + semantic


@pytest.mark.parametrize(
    "kind",
    [
        "call_args",
        "call_keywords",
        "bool_values",
        "compare_values",
        "listcomp_generators",
        "listcomp_ifs",
        "generator_generators",
        "generator_ifs",
    ],
)
def test_every_candidate_ast_list_field_rejects_2049_items(kind):
    result = _extract(_first_claim(_wide_expression(kind, 2049)))
    assert result["terminal_code"] == "G11L_EXTRACTION_FAILED:sanitization"
    assert all(item["classification"] == "not_evaluated" for item in result["groups"].values())


@pytest.mark.parametrize(
    "lines",
    [
        [
            'assert root["schema"] == "language-mechanics-v4-development-failure-v1"',
            'assert root["condition_metrics"] == "https://invented.invalid"',
        ],
        [
            'assert root["schema"] == "language-mechanics-v4-study-result-v1"',
            'assert root["event"] == "attempt_started"',
            'assert root["schema_version"] == "https://invented.invalid"',
        ],
        [
            'assert outer["schema"] == "language-mechanics-v4-study-result-v1"',
            "def nested():",
            '    assert outer["schema_version"] == "https://invented.invalid"',
        ],
    ],
)
def test_wrong_kind_incompatible_and_cross_scope_graphs_are_ignored(lines):
    result = _extract(_source(lines))
    assert result["classification"] == "missing"


def test_conflicting_dual_claim_and_classification_precedence():
    evaluator = _first_claim("1")
    publisher = _first_claim("2")
    result = _extract(evaluator, publisher)
    assert result["classification"] == "conflicting"
    assert result["failed_group"] == "schema_version_contracts"
    record = result["groups"]["schema_version_contracts"]
    assert record["coverage"] == "incomplete"
    assert record["builtin_type_contract"] == {}


@pytest.mark.parametrize(
    "seam",
    [
        "_validate_argument_types",
        "_validate_metadata_attestation",
        "_decode_and_parse_evaluator",
        "_decode_and_parse_publisher",
        "_collect_and_sanitize_candidate_graph",
        "_resolve_evidence",
        "_classify_all_groups",
        "_select_semantic_terminal",
        "_build_public_result",
        "_sanitize_public_result",
    ],
)
def test_each_private_stage_exception_becomes_minimal_internal(monkeypatch, seam):
    def explode(*_args):
        raise RuntimeError("INVENTED_PRIVATE_DETAIL")

    monkeypatch.setattr(owner, seam, explode)
    result = owner.extract_frozen_test_provenance(_complete_source(), b"", _metadata())
    assert result["terminal_code"] == "G11L_EXTRACTION_FAILED:internal"
    assert result["failed_group"] == "internal"
    assert not _contains(result, "INVENTED_PRIVATE_DETAIL")
    assert all(item["classification"] == "not_evaluated" for item in result["groups"].values())
    if seam in ("_validate_argument_types", "_validate_metadata_attestation"):
        assert result["metadata_attestation"] is None
    else:
        assert result["metadata_attestation"] == _metadata()


@pytest.mark.parametrize(
    "seam",
    [
        "_collect_and_sanitize_candidate_graph",
        "_build_public_result",
        "_sanitize_public_result",
    ],
)
def test_escaping_private_sanitization_exception_from_seam_is_internal(monkeypatch, seam):
    def explode(*_args):
        raise owner._SanitizationError()

    monkeypatch.setattr(owner, seam, explode)
    result = owner.extract_frozen_test_provenance(_complete_source(), b"", _metadata())
    assert result["terminal_code"] == "G11L_EXTRACTION_FAILED:internal"
    assert result["failed_group"] == "internal"
    assert result["metadata_attestation"] == _metadata()
    assert all(item["classification"] == "not_evaluated" for item in result["groups"].values())


@pytest.mark.parametrize("source", [b"", _complete_source()])
def test_public_sanitizer_rejection_overrides_pending_terminal(monkeypatch, source):
    def malformed(*_args):
        return {}

    monkeypatch.setattr(owner, "_build_public_result", malformed)
    result = owner.extract_frozen_test_provenance(source, b"", _metadata())
    assert result["terminal_code"] == "G11L_EXTRACTION_FAILED:sanitization"
    assert all(item["classification"] == "not_evaluated" for item in result["groups"].values())


def test_public_sanitizer_rejects_deep_tagged_literal_schema_mutation(monkeypatch):
    original = owner._build_public_result

    def malformed(pending, metadata):
        result = original(pending, metadata)
        group = result["groups"]["schema_version_contracts"]
        group["literal_value_contract"]["study_result.schema_version"] = {
            "kind": "scalar",
            "builtin_type": "int",
        }
        return result

    monkeypatch.setattr(owner, "_build_public_result", malformed)
    result = owner.extract_frozen_test_provenance(_complete_source(), b"", _metadata())
    assert result["terminal_code"] == "G11L_EXTRACTION_FAILED:sanitization"


def test_public_sanitizer_rejects_noncanonical_float_hex(monkeypatch):
    original = owner._build_public_result

    def malformed(pending, metadata):
        result = original(pending, metadata)
        group = result["groups"]["schema_version_contracts"]
        locator = "study_result.schema_version"
        group["builtin_type_contract"][locator] = [
            {"path": [], "builtin_type": "float"}
        ]
        group["literal_value_contract"][locator] = {
            "kind": "scalar",
            "builtin_type": "float",
            "value_hex": "0xnot-a-floatp+0",
        }
        return result

    monkeypatch.setattr(owner, "_build_public_result", malformed)
    result = owner.extract_frozen_test_provenance(_complete_source(), b"", _metadata())
    assert result["terminal_code"] == "G11L_EXTRACTION_FAILED:sanitization"


def test_owner_static_import_capability_private_seams_and_public_surface():
    source = inspect.getsource(owner)
    tree = ast.parse(source)
    imports = [node for node in ast.walk(tree) if type(node) is ast.Import]
    import_from = [node for node in ast.walk(tree) if type(node) is ast.ImportFrom]
    assert len(imports) == 2
    assert [node.names[0].name for node in imports] == ["ast", "math"]
    assert all(len(node.names) == 1 and node.names[0].asname is None for node in imports)
    assert import_from == []
    body = tree.body
    if type(body[0]) is ast.Expr:
        body = body[1:]
    assert type(body[0]) is ast.Import and body[0].names[0].name == "ast"
    assert type(body[1]) is ast.Import and body[1].names[0].name == "math"
    forbidden_names = {
        "open",
        "compile",
        "eval",
        "exec",
        "__import__",
        "getattr",
        "setattr",
        "subprocess",
        "socket",
        "pathlib",
        "os",
        "sys",
        "importlib",
    }
    assert not {
        node.id for node in ast.walk(tree) if type(node) is ast.Name
    }.intersection(forbidden_names)
    assert owner.__all__ == ("extract_frozen_test_provenance",)
    for name in (
        "_validate_argument_types",
        "_validate_metadata_attestation",
        "_decode_and_parse_evaluator",
        "_decode_and_parse_publisher",
        "_collect_and_sanitize_candidate_graph",
        "_resolve_evidence",
        "_classify_all_groups",
        "_select_semantic_terminal",
        "_build_public_result",
        "_sanitize_public_result",
    ):
        assert callable(owner.__dict__[name])


def test_focused_test_import_boundary_is_exact():
    module = inspect.getmodule(test_focused_test_import_boundary_is_exact)
    tree = ast.parse(inspect.getsource(module))
    imported = []
    for node in tree.body:
        if type(node) is ast.Import:
            imported.extend(alias.name for alias in node.names)
        elif type(node) is ast.ImportFrom:
            imported.append("FROM:" + (node.module or ""))
    assert imported == [
        "ast",
        "inspect",
        "pytest",
        "qq_hermes_bridge.language_mechanics_v4_frozen_test_provenance_extractor",
    ]
