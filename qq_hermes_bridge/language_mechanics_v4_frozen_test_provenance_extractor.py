"""Pure invented-bytes AST provenance extractor for the Phase-17G11 V2 lane."""

import ast
import math


__all__ = ("extract_frozen_test_provenance",)


_RESULT_SCHEMA = "phase-17g11-v2-pure-extractor-result-v1"
_PROTOCOL_IDENTIFIER = "phase-17g11-terminal-artifact-verification-v2"
_METADATA_SCHEMA = "phase-17g11-v2-pure-extractor-metadata-attestation-v1"

_METADATA_KEYS = (
    "schema",
    "schema_version",
    "protocol_identifier",
    "g11j_decision_commit",
    "g11k_independent_check_commit",
    "g11l_anchor_commit",
    "evaluator_test_blob",
    "publisher_test_blob",
)
_METADATA_VALUES = (
    _METADATA_SCHEMA,
    1,
    _PROTOCOL_IDENTIFIER,
    "0c801dca4740e55fd11579d7e4293d47e7e35ee8",
    "15fb418e23e93651e0b28d2f8264671fec64f6a4",
    "e9b6d174b1c9f9c66132a93dc5c397440f4f8a43",
    "f4b3ac449c9a204544441c1f76004c8d2287bc9c",
    "cae6de0a9ff6c910e2443cf00f9dc178b53493a8",
)
_BLOB_BY_ROLE = {
    "evaluator": _METADATA_VALUES[6],
    "publisher": _METADATA_VALUES[7],
}

_GROUP_ORDER = (
    "schema_version_contracts",
    "receipt_serialized_contracts",
    "nested_aggregate_schema_contracts",
    "aggregate_fingerprint_section_hash_contracts",
    "schedules_serialized_contracts",
)
_GROUP_LOCATORS = {
    "schema_version_contracts": (
        "study_result.schema_version",
        "receipt_event.schema_version",
        "failure_artifact.schema_version",
    ),
    "receipt_serialized_contracts": (
        "attempt_started.details.requested_mode",
        "attempt_started.details.requested_flags",
        "attempt_started.details.initial_target_absence",
        "result_intent.details.requested_mode",
        "result_intent.details.requested_flags",
    ),
    "nested_aggregate_schema_contracts": (
        "condition_metrics",
        "typed_support",
        "contrasts",
        "bootstrap",
        "leave_one_group_out",
        "negative_controls",
        "silence",
        "schedules",
    ),
    "aggregate_fingerprint_section_hash_contracts": (
        "aggregate_symmetry_fingerprint.preimage",
        "aggregate_symmetry_fingerprint.comparison",
        "audit.aggregate_section_order",
        "audit.section_canonical_preimage",
        "audit.sha256_framing_domain",
        "audit.lowercase_64_comparison",
        "audit.root_section_hash_relationship",
    ),
    "schedules_serialized_contracts": (
        "schedules",
        "schedules.length_band_order",
        "schedules.inventory_validation",
        "schedules.schedule_validation",
    ),
}
_UNIQUE_LOCATORS = tuple(
    dict.fromkeys(locator for group in _GROUP_ORDER for locator in _GROUP_LOCATORS[group])
)

_RESULT_KEYS = (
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
_GROUP_KEYS = (
    "authoritative_role",
    "authoritative_blob",
    "builtin_type_contract",
    "field_key_order_contract",
    "literal_value_contract",
    "ast_provenance_categories",
    "classification",
    "coverage",
)
_ZERO_KEYS = (
    "worktree_test_reads",
    "source_reads",
    "source_imports",
    "compile_calls",
    "execute_calls",
    "pytest_calls",
    "artifact_reads",
    "fixed_input_reads",
    "selection_final_operations",
    "network_calls",
    "model_calls",
    "runtime_calls",
)
_FALSE_KEYS = (
    "source_provenance_extracted",
    "artifact_provenance_extracted",
    "runtime_provenance_extracted",
    "old_g11_success",
    "g12_authorized",
)
_CLASSIFICATIONS = (
    "not_evaluated",
    "missing",
    "partial",
    "derived",
    "source_referenced",
    "runtime_dependent",
    "conflicting",
    "complete",
)
_CLASSIFICATION_PRECEDENCE = (
    "conflicting",
    "runtime_dependent",
    "source_referenced",
    "derived",
    "partial",
    "missing",
    "complete",
)
_PROVENANCE_ORDER = ("literal_assertion", "same_blob_literal_name")

_SCHEMA_TO_KIND = {
    "language-mechanics-v4-study-result-v1": "study_result",
    "language-mechanics-v4-development-receipt-event-v1": "receipt_event",
    "language-mechanics-v4-development-failure-v1": "failure_artifact",
}
_EVENTS = (
    "attempt_started",
    "evaluation_completed",
    "result_intent",
    "result_committed",
    "failure_committed",
)
_STUDY_DIRECT = (
    "condition_metrics",
    "typed_support",
    "contrasts",
    "bootstrap",
    "leave_one_group_out",
    "negative_controls",
    "silence",
    "schedules",
)
_STUDY_NESTED = {
    ("aggregate_symmetry_fingerprint", "preimage"): "aggregate_symmetry_fingerprint.preimage",
    ("aggregate_symmetry_fingerprint", "comparison"): "aggregate_symmetry_fingerprint.comparison",
    ("audit", "aggregate_section_order"): "audit.aggregate_section_order",
    ("audit", "section_canonical_preimage"): "audit.section_canonical_preimage",
    ("audit", "sha256_framing_domain"): "audit.sha256_framing_domain",
    ("audit", "lowercase_64_comparison"): "audit.lowercase_64_comparison",
    ("audit", "root_section_hash_relationship"): "audit.root_section_hash_relationship",
    ("schedules", "length_band_order"): "schedules.length_band_order",
    ("schedules", "inventory_validation"): "schedules.inventory_validation",
    ("schedules", "schedule_validation"): "schedules.schedule_validation",
}

_MAX_DEPTH = 32
_MAX_NODES = 20000
_MAX_CONTAINER = 2048
_MAX_STRING = 1024
_MAX_INT_BITS = 256
_LEAKAGE_KEYS = (
    "source_text",
    "ast_dump",
    "function_name",
    "class_name",
    "test_name",
    "url",
    "prompt",
    "secret",
    "chat",
    "private_identifier",
    "exception",
)


class _SanitizationError(Exception):
    pass


def _fresh_zero_counts():
    return {key: 0 for key in _ZERO_KEYS}


def _fresh_false_claims():
    return {key: False for key in _FALSE_KEYS}


def _fresh_group_placeholder():
    return {
        "authoritative_role": None,
        "authoritative_blob": None,
        "builtin_type_contract": {},
        "field_key_order_contract": {},
        "literal_value_contract": {},
        "ast_provenance_categories": [],
        "classification": "not_evaluated",
        "coverage": "not_evaluated",
    }


def _fresh_groups_placeholder():
    return {group: _fresh_group_placeholder() for group in _GROUP_ORDER}


def _copy_metadata(metadata):
    return {key: metadata[key] for key in _METADATA_KEYS}


def _base_result(metadata):
    return {
        "schema": _RESULT_SCHEMA,
        "schema_version": 1,
        "status": "extraction_failed",
        "terminal_code": "G11L_EXTRACTION_FAILED:internal",
        "failed_group": "internal",
        "classification": "internal",
        "protocol_identifier": _PROTOCOL_IDENTIFIER,
        "metadata_attestation": _copy_metadata(metadata) if metadata is not None else None,
        "group_order": list(_GROUP_ORDER),
        "groups": _fresh_groups_placeholder(),
        "zero_counts": _fresh_zero_counts(),
        "false_claims": _fresh_false_claims(),
    }


def _minimal_result(kind, metadata):
    result = _base_result(metadata)
    result["terminal_code"] = "G11L_EXTRACTION_FAILED:" + kind
    result["failed_group"] = kind
    result["classification"] = kind
    return result


def _early_result(code, failed_group, metadata):
    result = _base_result(metadata)
    result["terminal_code"] = "G11L_EXTRACTION_FAILED:" + code
    result["failed_group"] = failed_group
    result["classification"] = code
    return result


def _validate_argument_types(evaluator_blob, publisher_blob, metadata_attestation):
    if type(evaluator_blob) is not bytes:
        return "evaluator_blob"
    if type(publisher_blob) is not bytes:
        return "publisher_blob"
    if type(metadata_attestation) is not dict:
        return "metadata_attestation"
    return None


def _is_lower_hex_40(value):
    if type(value) is not str or len(value) != 40:
        return False
    for char in value:
        if char not in "0123456789abcdef":
            return False
    return value != "0" * 40


def _validate_metadata_attestation(metadata):
    if type(metadata) is not dict:
        return None
    keys = tuple(metadata.keys())
    if len(keys) != len(_METADATA_KEYS) or any(type(key) is not str for key in keys):
        return None
    if keys != _METADATA_KEYS:
        return None
    for index, key in enumerate(_METADATA_KEYS):
        if type(key) is not str:
            return None
        value = metadata[key]
        expected = _METADATA_VALUES[index]
        if key == "schema_version":
            if type(value) is not int or value != expected:
                return None
        else:
            if type(value) is not str or value != expected:
                return None
    for key in _METADATA_KEYS[3:]:
        if not _is_lower_hex_40(metadata[key]):
            return None
    return _copy_metadata(metadata)


def _decode_and_parse_evaluator(blob):
    try:
        text = blob.decode("utf-8", errors="strict")
        return ast.parse(text)
    except (UnicodeDecodeError, SyntaxError, ValueError, TypeError):
        return None


def _decode_and_parse_publisher(blob):
    try:
        text = blob.decode("utf-8", errors="strict")
        return ast.parse(text)
    except (UnicodeDecodeError, SyntaxError, ValueError, TypeError):
        return None


def _new_scope(parent, kind):
    return {
        "parent": parent,
        "kind": kind,
        "counter": 0,
        "bindings": {},
        "stars": [],
        "assertions": [],
        "children": [],
    }


def _next_order(scope):
    scope["counter"] += 1
    return scope["counter"]


def _add_binding(scope, name, binding):
    if type(name) is not str:
        return
    if name not in scope["bindings"]:
        scope["bindings"][name] = []
    scope["bindings"][name].append(binding)


def _binding(scope, name, kind, order, branch_local, rhs=None, direct_body=False):
    _add_binding(
        scope,
        name,
        {
            "kind": kind,
            "order": order,
            "branch_local": branch_local,
            "rhs": rhs,
            "direct_body": direct_body,
        },
    )


def _target_names(node):
    names = []
    if type(node) is ast.Name:
        names.append(node.id)
    elif type(node) in (ast.Tuple, ast.List):
        for item in node.elts:
            names.extend(_target_names(item))
    elif type(node) is ast.Starred:
        names.extend(_target_names(node.value))
    return names


def _function_parameter_names(arguments):
    names = []
    for item in arguments.posonlyargs:
        names.append(item.arg)
    for item in arguments.args:
        names.append(item.arg)
    if arguments.vararg is not None:
        names.append(arguments.vararg.arg)
    for item in arguments.kwonlyargs:
        names.append(item.arg)
    if arguments.kwarg is not None:
        names.append(arguments.kwarg.arg)
    return names


def _scan_function_header_expressions(statement, scope, branch_local):
    for decorator in statement.decorator_list:
        _scan_expression_headers(decorator, scope, branch_local, False)
    for default in statement.args.defaults:
        _scan_expression_headers(default, scope, branch_local, False)
    for default in statement.args.kw_defaults:
        if default is not None:
            _scan_expression_headers(default, scope, branch_local, False)
    arguments = list(statement.args.posonlyargs) + list(statement.args.args)
    arguments += list(statement.args.kwonlyargs)
    if statement.args.vararg is not None:
        arguments.append(statement.args.vararg)
    if statement.args.kwarg is not None:
        arguments.append(statement.args.kwarg)
    for argument in arguments:
        if argument.annotation is not None:
            _scan_expression_headers(argument.annotation, scope, branch_local, False)
    if statement.returns is not None:
        _scan_expression_headers(statement.returns, scope, branch_local, False)
    for field_name, value in ast.iter_fields(statement):
        if field_name == "type_params":
            _scan_header_value(value, scope, branch_local, False)


def _scan_class_header_expressions(statement, scope, branch_local):
    for decorator in statement.decorator_list:
        _scan_expression_headers(decorator, scope, branch_local, False)
    for base in statement.bases:
        _scan_expression_headers(base, scope, branch_local, False)
    for keyword in statement.keywords:
        _scan_expression_headers(keyword.value, scope, branch_local, False)
    for field_name, value in ast.iter_fields(statement):
        if field_name == "type_params":
            _scan_header_value(value, scope, branch_local, False)


def _scan_expression_headers(node, scope, branch_local, expression_local):
    local = expression_local or type(node) in (
        ast.Lambda,
        ast.ListComp,
        ast.SetComp,
        ast.DictComp,
        ast.GeneratorExp,
    )
    if type(node) is ast.NamedExpr and not local:
        order = _next_order(scope)
        for name in _target_names(node.target):
            _binding(scope, name, "namedexpr", order, branch_local)
    for field_name, value in ast.iter_fields(node):
        if field_name != "ctx":
            _scan_header_value(value, scope, branch_local, local)


def _scan_header_value(value, scope, branch_local, expression_local):
    if isinstance(value, ast.expr):
        _scan_expression_headers(value, scope, branch_local, expression_local)
    elif type(value) is list:
        for child in value:
            _scan_header_value(child, scope, branch_local, expression_local)
    elif isinstance(value, ast.AST) and not isinstance(value, ast.stmt):
        for field_name, child in ast.iter_fields(value):
            if field_name != "ctx":
                _scan_header_value(child, scope, branch_local, expression_local)


def _pattern_names(pattern):
    names = []
    if type(pattern) is ast.MatchAs and pattern.name is not None:
        names.append(pattern.name)
    elif type(pattern) is ast.MatchStar and pattern.name is not None:
        names.append(pattern.name)
    elif type(pattern) is ast.MatchMapping and pattern.rest is not None:
        names.append(pattern.rest)
    for _, value in ast.iter_fields(pattern):
        if isinstance(value, ast.pattern):
            names.extend(_pattern_names(value))
        elif type(value) is list:
            for child in value:
                if isinstance(child, ast.pattern):
                    names.extend(_pattern_names(child))
    return names


def _scan_statements(statements, scope, branch_local=False, direct_body=True):
    for statement in statements:
        order = _next_order(scope)
        exact = type(statement)
        if exact is ast.Import:
            for alias_index, alias in enumerate(statement.names):
                name = alias.asname if alias.asname is not None else alias.name.split(".", 1)[0]
                _binding(
                    scope,
                    name,
                    "import_exact",
                    order,
                    branch_local,
                    rhs=alias_index,
                    direct_body=direct_body and not branch_local,
                )
        elif exact is ast.ImportFrom:
            for alias_index, alias in enumerate(statement.names):
                if alias.name == "*":
                    scope["stars"].append(
                        {
                            "order": order,
                            "branch_local": branch_local,
                            "direct_body": direct_body and not branch_local,
                            "alias_index": alias_index,
                        }
                    )
                else:
                    name = alias.asname if alias.asname is not None else alias.name
                    _binding(
                        scope,
                        name,
                        "import_exact",
                        order,
                        branch_local,
                        rhs=alias_index,
                        direct_body=direct_body and not branch_local,
                    )
        elif exact is ast.Assign:
            simple = len(statement.targets) == 1 and type(statement.targets[0]) is ast.Name
            for target in statement.targets:
                for name in _target_names(target):
                    _binding(
                        scope,
                        name,
                        "assign" if simple else "assign_other",
                        order,
                        branch_local,
                        rhs=statement.value if simple else None,
                    )
            _scan_expression_headers(statement.value, scope, branch_local, False)
        elif exact is ast.AnnAssign:
            for name in _target_names(statement.target):
                _binding(scope, name, "annassign", order, branch_local)
            if statement.value is not None:
                _scan_expression_headers(statement.value, scope, branch_local, False)
        elif exact is ast.AugAssign:
            for name in _target_names(statement.target):
                _binding(scope, name, "augassign", order, branch_local)
            _scan_expression_headers(statement.value, scope, branch_local, False)
        elif exact is ast.Delete:
            for target in statement.targets:
                for name in _target_names(target):
                    _binding(scope, name, "delete", order, branch_local)
        elif exact in (ast.FunctionDef, ast.AsyncFunctionDef):
            _binding(scope, statement.name, "definition", order, branch_local)
            _scan_function_header_expressions(statement, scope, branch_local)
            child = _new_scope(scope, "async_function" if exact is ast.AsyncFunctionDef else "function")
            scope["children"].append(child)
            for name in _function_parameter_names(statement.args):
                _binding(child, name, "parameter", 0, False)
            _scan_statements(statement.body, child, False, True)
        elif exact is ast.ClassDef:
            _binding(scope, statement.name, "definition", order, branch_local)
            _scan_class_header_expressions(statement, scope, branch_local)
            child = _new_scope(scope, "class")
            scope["children"].append(child)
            _scan_statements(statement.body, child, False, True)
        elif exact is ast.Assert:
            scope["assertions"].append({"order": order, "node": statement})
            _scan_expression_headers(statement.test, scope, branch_local, False)
            if statement.msg is not None:
                _scan_expression_headers(statement.msg, scope, branch_local, False)
        elif exact in (ast.For, ast.AsyncFor):
            for name in _target_names(statement.target):
                _binding(scope, name, "loop_target", order, branch_local)
            _scan_expression_headers(statement.iter, scope, branch_local, False)
            _scan_statements(statement.body, scope, True, False)
            _scan_statements(statement.orelse, scope, True, False)
        elif exact in (ast.With, ast.AsyncWith):
            for item in statement.items:
                _scan_expression_headers(item.context_expr, scope, branch_local, False)
                if item.optional_vars is not None:
                    for name in _target_names(item.optional_vars):
                        _binding(scope, name, "with_target", order, branch_local)
            _scan_statements(statement.body, scope, True, False)
        elif exact in (ast.Try, ast.TryStar):
            _scan_statements(statement.body, scope, True, False)
            for handler in statement.handlers:
                if handler.type is not None:
                    _scan_expression_headers(handler.type, scope, branch_local, False)
                if handler.name is not None:
                    _binding(scope, handler.name, "except_target", order, True)
                _scan_statements(handler.body, scope, True, False)
            _scan_statements(statement.orelse, scope, True, False)
            _scan_statements(statement.finalbody, scope, True, False)
        elif exact is ast.Match:
            _scan_expression_headers(statement.subject, scope, branch_local, False)
            for case in statement.cases:
                for name in _pattern_names(case.pattern):
                    _binding(scope, name, "match_target", order, True)
                if case.guard is not None:
                    _scan_expression_headers(case.guard, scope, True, False)
                _scan_statements(case.body, scope, True, False)
        else:
            for field_name, value in ast.iter_fields(statement):
                if field_name in ("body", "orelse", "finalbody") and type(value) is list:
                    _scan_statements(value, scope, True, False)
                elif field_name == "handlers" and type(value) is list:
                    for handler in value:
                        _scan_statements(handler.body, scope, True, False)
                elif field_name == "cases" and type(value) is list:
                    for case in value:
                        _scan_statements(case.body, scope, True, False)
                elif isinstance(value, ast.expr):
                    _scan_expression_headers(value, scope, branch_local, False)
                elif type(value) is list or isinstance(value, ast.AST):
                    _scan_header_value(value, scope, branch_local, False)


def _locator_shape(node):
    segments = []
    current = node
    while type(current) is ast.Subscript:
        slice_node = current.slice
        if type(slice_node) is not ast.Constant or type(slice_node.value) is not str:
            return None
        segments.append(slice_node.value)
        current = current.value
    if type(current) is not ast.Name or not segments:
        return None
    segments.reverse()
    return current.id, tuple(segments)


def _equality_orientation(assert_node):
    test = assert_node.test
    if type(test) is not ast.Compare or len(test.ops) != 1 or type(test.ops[0]) is not ast.Eq:
        return None
    if len(test.comparators) != 1:
        return None
    left = _locator_shape(test.left)
    right = _locator_shape(test.comparators[0])
    if (left is None) == (right is None):
        return None
    if left is not None:
        return left, test.comparators[0]
    return right, test.left


def _import_header_state(scope, identifier, assertion_order):
    headers = scope["bindings"].get(identifier, [])
    imports = [header for header in headers if header["kind"] == "import_exact"]
    applicable_star = any(star["order"] < assertion_order for star in scope["stars"])
    if applicable_star:
        return "import_ambiguous_runtime"
    if not imports:
        return "no_import_fact"
    if len(imports) != 1:
        return "import_ambiguous_runtime"
    selected = imports[0]
    if (
        not selected["direct_body"]
        or selected["branch_local"]
        or selected["order"] >= assertion_order
        or len(headers) != 1
    ):
        return "import_ambiguous_runtime"
    return "exact_import_source"


def _eligible_assignment(scope, identifier, assertion_order):
    headers = scope["bindings"].get(identifier, [])
    if len(headers) != 1:
        return None
    header = headers[0]
    if (
        header["kind"] != "assign"
        or header["branch_local"]
        or header["order"] >= assertion_order
        or header["rhs"] is None
    ):
        return None
    return header["rhs"]


def _registered_scalar(node, scope, assertion_order):
    if type(node) is ast.Constant and type(node.value) is str:
        return node.value
    if type(node) is ast.Name:
        rhs = _eligible_assignment(scope, node.id, assertion_order)
        if type(rhs) is ast.Constant and type(rhs.value) is str:
            return rhs.value
    return None


def _root_bindings(scope, before_order):
    bindings = {}
    for item in scope["assertions"]:
        if item["order"] >= before_order:
            continue
        oriented = _equality_orientation(item["node"])
        if oriented is None:
            continue
        locator, expected = oriented
        root, segments = locator
        if segments not in (("schema",), ("event",)):
            continue
        value = _registered_scalar(expected, scope, item["order"])
        if value is None:
            continue
        if root not in bindings:
            bindings[root] = {"kinds": [], "events": []}
        if segments == ("schema",) and value in _SCHEMA_TO_KIND:
            bindings[root]["kinds"].append(_SCHEMA_TO_KIND[value])
        elif segments == ("event",) and value in _EVENTS:
            bindings[root]["kinds"].append("receipt_event")
            bindings[root]["events"].append(value)
    return bindings


def _bound_root(scope, root, order):
    record = _root_bindings(scope, order).get(root)
    if record is None or not record["kinds"]:
        return None
    kinds = tuple(dict.fromkeys(record["kinds"]))
    events = tuple(dict.fromkeys(record["events"]))
    if len(kinds) != 1 or len(events) > 1:
        return None
    return {"kind": kinds[0], "event": events[0] if events else None}


def _canonical_locator(binding, segments):
    kind = binding["kind"]
    if segments == ("schema_version",):
        candidate = kind + ".schema_version"
        return candidate if candidate in _UNIQUE_LOCATORS else None
    if kind == "study_result":
        if len(segments) == 1 and segments[0] in _STUDY_DIRECT:
            return segments[0]
        return _STUDY_NESTED.get(segments)
    if kind == "receipt_event" and binding["event"] in ("attempt_started", "result_intent"):
        if len(segments) == 2 and segments[0] == "details":
            candidate = binding["event"] + ".details." + segments[1]
            return candidate if candidate in _UNIQUE_LOCATORS else None
    return None


def _scan_candidate_limits(node, counter, depth=0):
    if depth > _MAX_DEPTH:
        raise _SanitizationError()
    counter[0] += 1
    if counter[0] > _MAX_NODES:
        raise _SanitizationError()
    if type(node) is ast.Constant:
        value = node.value
        if type(value) is str:
            if len(value) > _MAX_STRING or _unsafe_string(value):
                raise _SanitizationError()
        elif type(value) is int and not isinstance(value, bool):
            if value.bit_length() > _MAX_INT_BITS:
                raise _SanitizationError()
        return
    if type(node) in (ast.Tuple, ast.List, ast.Set):
        if len(node.elts) > _MAX_CONTAINER:
            raise _SanitizationError()
    elif type(node) is ast.Dict:
        if len(node.keys) > _MAX_CONTAINER:
            raise _SanitizationError()
    for _, value in ast.iter_fields(node):
        _scan_candidate_limit_value(value, counter, depth + 1)


def _scan_candidate_limit_value(value, counter, depth):
    if isinstance(value, ast.expr):
        _scan_candidate_limits(value, counter, depth)
    elif type(value) is list:
        if len(value) > _MAX_CONTAINER:
            raise _SanitizationError()
        for child in value:
            _scan_candidate_limit_value(child, counter, depth)
    elif isinstance(value, ast.AST) and not isinstance(value, (ast.operator, ast.unaryop, ast.boolop, ast.cmpop, ast.expr_context)):
        for _, child in ast.iter_fields(value):
            _scan_candidate_limit_value(child, counter, depth)


def _collect_scope_candidates(scope, role, counter, output):
    for item in scope["assertions"]:
        oriented = _equality_orientation(item["node"])
        if oriented is None:
            continue
        locator, expected = oriented
        root, segments = locator
        if segments in (("schema",), ("event",)):
            continue
        binding = _bound_root(scope, root, item["order"])
        if binding is None:
            continue
        canonical = _canonical_locator(binding, segments)
        if canonical is None:
            continue
        _scan_candidate_limits(expected, counter)
        if type(expected) is ast.Name:
            rhs = _eligible_assignment(scope, expected.id, item["order"])
            if rhs is not None:
                _scan_candidate_limits(rhs, counter)
        output.append(
            {
                "scope": scope,
                "order": item["order"],
                "locator": canonical,
                "expected": expected,
                "role": role,
            }
        )
    for child in scope["children"]:
        _collect_scope_candidates(child, role, counter, output)


def _build_scope_tree(tree):
    root = _new_scope(None, "module")
    _scan_statements(tree.body, root, False, True)
    return root


def _collect_and_sanitize_candidate_graph(evaluator_tree, publisher_tree):
    try:
        counter = [0]
        candidates = []
        evaluator_scope = _build_scope_tree(evaluator_tree)
        publisher_scope = _build_scope_tree(publisher_tree)
        _collect_scope_candidates(evaluator_scope, "evaluator", counter, candidates)
        _collect_scope_candidates(publisher_scope, "publisher", counter, candidates)
        return {"candidates": candidates}
    except _SanitizationError:
        return None


def _state(name, value=None):
    return {"state": name, "value": value}


def _combine_states(states, base=None):
    names = [item["state"] for item in states]
    if base is not None:
        names.append(base)
    for name in ("conflicting", "runtime_dependent", "source_referenced", "derived"):
        if name in names:
            return _state(name)
    return _state("complete")


def _unsafe_string(value):
    if "://" in value:
        return True
    for char in value:
        code = ord(char)
        if code <= 31 or 127 <= code <= 159:
            return True
    return False


def _scalar_literal(value):
    if value is None:
        return {"kind": "scalar", "builtin_type": "none", "value": None}
    if type(value) is bool:
        return {"kind": "scalar", "builtin_type": "bool", "value": value}
    if type(value) is int:
        return {"kind": "scalar", "builtin_type": "int", "value": value}
    if type(value) is float:
        return {"kind": "scalar", "builtin_type": "float", "value_hex": float.hex(value).lower()}
    if type(value) is str:
        return {"kind": "scalar", "builtin_type": "str", "value": value}
    return None


def _literal_key(value):
    kind = value["kind"]
    builtin_type = value["builtin_type"]
    if kind == "scalar":
        scalar = value["value_hex"] if builtin_type == "float" else value["value"]
        return (kind, builtin_type, scalar)
    if kind == "sequence":
        return (kind, builtin_type, tuple(_literal_key(item) for item in value["items"]))
    if kind == "mapping":
        return (
            kind,
            builtin_type,
            tuple((_literal_key(item["key"]), _literal_key(item["value"])) for item in value["entries"]),
        )
    return (kind, builtin_type, tuple(_literal_key(item) for item in value["members"]))


def _literal_sort_key(value):
    ranks = {"none": 0, "bool": 1, "int": 2, "float": 3, "str": 4, "tuple": 5}
    builtin_type = value["builtin_type"]
    if builtin_type == "none":
        body = ()
    elif builtin_type == "bool":
        body = (1 if value["value"] else 0,)
    elif builtin_type == "int":
        body = (value["value"],)
    elif builtin_type == "float":
        body = (value["value_hex"],)
    elif builtin_type == "str":
        body = (value["value"],)
    else:
        body = tuple(_literal_sort_key(item) for item in value["items"])
    return (ranks[builtin_type], body)


def _is_hashable_literal(value):
    builtin_type = value["builtin_type"]
    if builtin_type in ("none", "bool", "int", "float", "str"):
        return True
    if builtin_type == "tuple":
        return all(_is_hashable_literal(item) for item in value["items"])
    return False


def _expression_children(node):
    children = []
    for _, value in ast.iter_fields(node):
        _append_expression_children(value, children)
    return children


def _append_expression_children(value, output):
    if isinstance(value, ast.expr):
        output.append(value)
    elif type(value) is list:
        for child in value:
            _append_expression_children(child, output)
    elif isinstance(value, ast.AST) and not isinstance(value, (ast.operator, ast.unaryop, ast.boolop, ast.cmpop, ast.expr_context)):
        for _, child in ast.iter_fields(value):
            _append_expression_children(child, output)


def _classify_container(node, scope, order, expression_local):
    exact = type(node)
    if exact in (ast.Tuple, ast.List):
        child_states = [_classify_direct_expr(item, scope, order, expression_local) for item in node.elts]
        combined = _combine_states(child_states)
        if combined["state"] != "complete":
            return combined
        return _state(
            "complete",
            {
                "kind": "sequence",
                "builtin_type": "tuple" if exact is ast.Tuple else "list",
                "items": [item["value"] for item in child_states],
            },
        )
    if exact is ast.Dict:
        child_states = []
        entries = []
        keys_seen = []
        duplicate = False
        for key_node, value_node in zip(node.keys, node.values):
            if key_node is None:
                child_states.append(_state("derived"))
                child_states.append(_classify_direct_expr(value_node, scope, order, expression_local))
                continue
            key_state = _classify_direct_expr(key_node, scope, order, expression_local)
            value_state = _classify_direct_expr(value_node, scope, order, expression_local)
            child_states.extend((key_state, value_state))
            if key_state["state"] == "complete":
                if not _is_hashable_literal(key_state["value"]):
                    child_states.append(_state("derived"))
                else:
                    key_id = _literal_key(key_state["value"])
                    if key_id in keys_seen:
                        duplicate = True
                    keys_seen.append(key_id)
            if key_state["state"] == "complete" and value_state["state"] == "complete":
                entries.append({"key": key_state["value"], "value": value_state["value"]})
        combined = _combine_states(child_states, "conflicting" if duplicate else None)
        if combined["state"] != "complete":
            return combined
        return _state("complete", {"kind": "mapping", "builtin_type": "dict", "entries": entries})
    if exact is ast.Set:
        child_states = [_classify_direct_expr(item, scope, order, expression_local) for item in node.elts]
        combined = _combine_states(child_states)
        if combined["state"] != "complete":
            return combined
        members = []
        seen = []
        for item in child_states:
            if not _is_hashable_literal(item["value"]):
                return _state("derived")
            key = _literal_key(item["value"])
            if key not in seen:
                seen.append(key)
                members.append(item["value"])
        members.sort(key=_literal_sort_key)
        return _state("complete", {"kind": "set", "builtin_type": "set", "members": members})
    return None


def _classify_direct_expr(node, scope, order, expression_local=False):
    exact = type(node)
    if exact is ast.Name:
        if expression_local:
            return _state("runtime_dependent")
        header_state = _import_header_state(scope, node.id, order)
        if header_state == "exact_import_source":
            return _state("source_referenced")
        return _state("runtime_dependent")
    if exact is ast.Constant:
        value = node.value
        if value is None or type(value) in (bool, int, str):
            return _state("complete", _scalar_literal(value))
        if type(value) is float and math.isfinite(value):
            return _state("complete", _scalar_literal(value))
        return _state("derived")
    if exact is ast.UnaryOp:
        if (
            type(node.op) in (ast.UAdd, ast.USub)
            and type(node.operand) is ast.Constant
            and type(node.operand.value) in (int, float)
            and type(node.operand.value) is not bool
            and (type(node.operand.value) is int or math.isfinite(node.operand.value))
        ):
            value = node.operand.value
            normalized = value if type(node.op) is ast.UAdd else -value
            return _state("complete", _scalar_literal(normalized))
        children = [_classify_direct_expr(child, scope, order, expression_local) for child in _expression_children(node)]
        return _combine_states(children, "derived")
    if exact in (ast.Tuple, ast.List, ast.Dict, ast.Set):
        return _classify_container(node, scope, order, expression_local)
    local_family = exact in (ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
    child_local = expression_local or local_family
    children = [_classify_direct_expr(child, scope, order, child_local) for child in _expression_children(node)]
    if exact in (
        ast.Call,
        ast.Lambda,
        ast.Await,
        ast.Yield,
        ast.YieldFrom,
        ast.ListComp,
        ast.SetComp,
        ast.DictComp,
        ast.GeneratorExp,
    ):
        base = "runtime_dependent"
    elif exact in (ast.Attribute, ast.Subscript):
        base = "source_referenced"
    else:
        base = "derived"
    return _combine_states(children, base)


def _classify_whole_name(node, scope, order):
    header_state = _import_header_state(scope, node.id, order)
    if header_state == "exact_import_source":
        return _state("source_referenced"), None
    if header_state == "import_ambiguous_runtime":
        return _state("runtime_dependent"), None
    rhs = _eligible_assignment(scope, node.id, order)
    if rhs is None:
        return _state("runtime_dependent"), None
    result = _classify_direct_expr(rhs, scope, order, False)
    if result["state"] == "complete":
        return result, "same_blob_literal_name"
    return result, None


def _resolve_evidence(graph):
    resolved = []
    for candidate in graph["candidates"]:
        expected = candidate["expected"]
        if type(expected) is ast.Name:
            result, category = _classify_whole_name(
                expected, candidate["scope"], candidate["order"]
            )
        else:
            result = _classify_direct_expr(
                expected, candidate["scope"], candidate["order"], False
            )
            category = "literal_assertion"
        resolved.append(
            {
                "locator": candidate["locator"],
                "role": candidate["role"],
                "state": result["state"],
                "value": result["value"],
                "category": category,
            }
        )
    return resolved


def _locator_facts(resolved):
    facts = {}
    for locator in _UNIQUE_LOCATORS:
        facts[locator] = {
            "covered": False,
            "states": [],
            "claims": [],
            "categories": [],
            "roles": [],
            "conflict": False,
        }
    for item in resolved:
        fact = facts[item["locator"]]
        fact["covered"] = True
        if item["state"] == "complete":
            fact["claims"].append(item["value"])
            fact["roles"].append(item["role"])
        else:
            fact["states"].append(item["state"])
        if item["category"] is not None and item["category"] not in fact["categories"]:
            fact["categories"].append(item["category"])
    for fact in facts.values():
        if fact["claims"]:
            first = _literal_key(fact["claims"][0])
            for value in fact["claims"][1:]:
                if _literal_key(value) != first:
                    fact["conflict"] = True
                    break
    return facts


def _classify_all_groups(resolved):
    facts = _locator_facts(resolved)
    groups = {}
    for group in _GROUP_ORDER:
        locators = _GROUP_LOCATORS[group]
        covered = sum(1 for locator in locators if facts[locator]["covered"])
        present_states = []
        categories = []
        for locator in locators:
            fact = facts[locator]
            if fact["conflict"]:
                present_states.append("conflicting")
            present_states.extend(fact["states"])
            for category in fact["categories"]:
                if category not in categories:
                    categories.append(category)
        if any(facts["schedules"]["conflict"] for _ in (0,)) and group in (
            "nested_aggregate_schema_contracts",
            "schedules_serialized_contracts",
        ):
            present_states.append("conflicting")
        if covered == 0:
            coverage = "absent"
        elif covered < len(locators):
            coverage = "incomplete"
        else:
            coverage = "complete"
        if covered == 0:
            present_states.append("missing")
        elif covered < len(locators):
            present_states.append("partial")
        else:
            all_complete = all(
                facts[locator]["claims"] and not facts[locator]["states"] and not facts[locator]["conflict"]
                for locator in locators
            )
            if all_complete:
                present_states.append("complete")
        classification = "complete"
        for option in _CLASSIFICATION_PRECEDENCE:
            if option in present_states:
                classification = option
                break
        groups[group] = {
            "classification": classification,
            "coverage": coverage,
            "categories": [item for item in _PROVENANCE_ORDER if item in categories],
        }
    return {"facts": facts, "groups": groups}


def _select_semantic_terminal(classified):
    for group in _GROUP_ORDER:
        classification = classified["groups"][group]["classification"]
        if classification != "complete":
            return {
                "success": False,
                "failed_group": group,
                "classification": classification,
                "classified": classified,
            }
    return {
        "success": True,
        "failed_group": None,
        "classification": "complete",
        "classified": classified,
    }


def _path_segment(kind, index):
    return {"kind": kind, "index": index}


def _type_records(value, path=None, output=None):
    if path is None:
        path = []
    if output is None:
        output = []
    output.append({"path": [dict(item) for item in path], "builtin_type": value["builtin_type"]})
    kind = value["kind"]
    if kind == "sequence":
        segment_kind = "tuple_index" if value["builtin_type"] == "tuple" else "list_index"
        for index, item in enumerate(value["items"]):
            _type_records(item, path + [_path_segment(segment_kind, index)], output)
    elif kind == "mapping":
        for index, entry in enumerate(value["entries"]):
            _type_records(entry["key"], path + [_path_segment("dict_key", index)], output)
            _type_records(entry["value"], path + [_path_segment("dict_value", index)], output)
    elif kind == "set":
        for index, item in enumerate(value["members"]):
            _type_records(item, path + [_path_segment("set_member", index)], output)
    return output


def _key_order_records(value, path=None, output=None):
    if path is None:
        path = []
    if output is None:
        output = []
    kind = value["kind"]
    if kind == "mapping":
        output.append(
            {
                "path": [dict(item) for item in path],
                "keys": [_deep_copy_literal(entry["key"]) for entry in value["entries"]],
            }
        )
        for index, entry in enumerate(value["entries"]):
            _key_order_records(entry["key"], path + [_path_segment("dict_key", index)], output)
            _key_order_records(entry["value"], path + [_path_segment("dict_value", index)], output)
    elif kind == "sequence":
        segment_kind = "tuple_index" if value["builtin_type"] == "tuple" else "list_index"
        for index, item in enumerate(value["items"]):
            _key_order_records(item, path + [_path_segment(segment_kind, index)], output)
    elif kind == "set":
        for index, item in enumerate(value["members"]):
            _key_order_records(item, path + [_path_segment("set_member", index)], output)
    return output


def _deep_copy_literal(value):
    kind = value["kind"]
    builtin_type = value["builtin_type"]
    if kind == "scalar":
        if builtin_type == "float":
            return {"kind": "scalar", "builtin_type": "float", "value_hex": value["value_hex"]}
        return {"kind": "scalar", "builtin_type": builtin_type, "value": value["value"]}
    if kind == "sequence":
        return {
            "kind": "sequence",
            "builtin_type": builtin_type,
            "items": [_deep_copy_literal(item) for item in value["items"]],
        }
    if kind == "mapping":
        return {
            "kind": "mapping",
            "builtin_type": "dict",
            "entries": [
                {"key": _deep_copy_literal(item["key"]), "value": _deep_copy_literal(item["value"])}
                for item in value["entries"]
            ],
        }
    return {
        "kind": "set",
        "builtin_type": "set",
        "members": [_deep_copy_literal(item) for item in value["members"]],
    }


def _schema_projection(value, key_position=False):
    kind = value["kind"]
    if kind == "scalar":
        if key_position:
            return _deep_copy_literal(value)
        return {"kind": "scalar_type", "builtin_type": value["builtin_type"]}
    if kind == "sequence":
        descendant_key_position = key_position and value["builtin_type"] == "tuple"
        return {
            "kind": "sequence",
            "builtin_type": value["builtin_type"],
            "items": [
                _schema_projection(item, descendant_key_position)
                for item in value["items"]
            ],
        }
    if kind == "mapping":
        return {
            "kind": "mapping",
            "builtin_type": "dict",
            "entries": [
                {
                    "key": _schema_projection(item["key"], True),
                    "value": _schema_projection(item["value"], False),
                }
                for item in value["entries"]
            ],
        }
    return {
        "kind": "set",
        "builtin_type": "set",
        "members": [_schema_projection(item, False) for item in value["members"]],
    }


def _group_authority(locators, facts):
    roles = []
    for locator in locators:
        for role in facts[locator]["roles"]:
            if role not in roles:
                roles.append(role)
    if roles == ["evaluator"]:
        return "evaluator", _BLOB_BY_ROLE["evaluator"]
    if roles == ["publisher"]:
        return "publisher", _BLOB_BY_ROLE["publisher"]
    return "both", [_BLOB_BY_ROLE["evaluator"], _BLOB_BY_ROLE["publisher"]]


def _build_public_result(pending, metadata):
    classified = pending["classified"]
    result = _base_result(metadata)
    if pending["success"]:
        result["status"] = "extraction_passed"
        result["terminal_code"] = "G11L_EXTRACTION_PASSED"
        result["failed_group"] = None
        result["classification"] = "complete"
    else:
        result["terminal_code"] = "G11L_EXTRACTION_FAILED:" + pending["classification"]
        result["failed_group"] = pending["failed_group"]
        result["classification"] = pending["classification"]
    groups = {}
    for group in _GROUP_ORDER:
        summary = classified["groups"][group]
        record = _fresh_group_placeholder()
        record["ast_provenance_categories"] = list(summary["categories"])
        record["classification"] = summary["classification"]
        record["coverage"] = summary["coverage"]
        if pending["success"]:
            locators = _GROUP_LOCATORS[group]
            role, blob = _group_authority(locators, classified["facts"])
            record["authoritative_role"] = role
            record["authoritative_blob"] = blob
            for locator in locators:
                value = classified["facts"][locator]["claims"][0]
                record["builtin_type_contract"][locator] = _type_records(value)
                record["field_key_order_contract"][locator] = _key_order_records(value)
                record["literal_value_contract"][locator] = (
                    _schema_projection(value)
                    if group == "nested_aggregate_schema_contracts"
                    else _deep_copy_literal(value)
                )
        groups[group] = record
    result["groups"] = groups
    return result


def _scan_public_limits(value, counter, depth=0, inside_literal=False):
    if depth > _MAX_DEPTH:
        raise _SanitizationError()
    counter[0] += 1
    if counter[0] > _MAX_NODES:
        raise _SanitizationError()
    exact = type(value)
    if value is None or exact is bool:
        return
    if exact is int:
        if value.bit_length() > _MAX_INT_BITS:
            raise _SanitizationError()
        return
    if exact is str:
        if len(value) > _MAX_STRING or _unsafe_string(value):
            raise _SanitizationError()
        return
    if exact is list:
        if len(value) > _MAX_CONTAINER:
            raise _SanitizationError()
        for item in value:
            _scan_public_limits(item, counter, depth + 1, inside_literal)
        return
    if exact is dict:
        if len(value) > _MAX_CONTAINER:
            raise _SanitizationError()
        for key, item in value.items():
            if type(key) is not str:
                raise _SanitizationError()
            if not inside_literal and key in _LEAKAGE_KEYS:
                raise _SanitizationError()
            child_literal = inside_literal or key == "literal_value_contract"
            _scan_public_limits(key, counter, depth + 1, inside_literal)
            _scan_public_limits(item, counter, depth + 1, child_literal)
        return
    raise _SanitizationError()


def _validate_metadata_copy(value):
    return _validate_metadata_attestation(value) is not None


def _validate_tagged_path(value):
    if type(value) is not list:
        return False
    allowed = ("tuple_index", "list_index", "dict_key", "dict_value", "set_member")
    for segment in value:
        if type(segment) is not dict or tuple(segment.keys()) != ("kind", "index"):
            return False
        if type(segment["kind"]) is not str or segment["kind"] not in allowed:
            return False
        if type(segment["index"]) is not int or segment["index"] < 0:
            return False
    return True


def _valid_float_hex(value):
    if type(value) is not str or value != value.lower() or "p" not in value:
        return False
    if not (value.startswith("0x") or value.startswith("-0x")):
        return False
    try:
        parsed = float.fromhex(value)
    except (OverflowError, ValueError):
        return False
    return math.isfinite(parsed) and float.hex(parsed).lower() == value


def _validate_literal_node(value, allow_scalar_type=False):
    if type(value) is not dict or "kind" not in value or "builtin_type" not in value:
        return False
    kind = value["kind"]
    builtin_type = value["builtin_type"]
    if type(kind) is not str or type(builtin_type) is not str:
        return False
    if kind == "scalar_type":
        return (
            allow_scalar_type
            and tuple(value.keys()) == ("kind", "builtin_type")
            and builtin_type in ("none", "bool", "int", "float", "str")
        )
    if kind == "scalar":
        if builtin_type == "float":
            return tuple(value.keys()) == ("kind", "builtin_type", "value_hex") and _valid_float_hex(value["value_hex"])
        if tuple(value.keys()) != ("kind", "builtin_type", "value"):
            return False
        scalar = value["value"]
        if builtin_type == "none":
            return scalar is None
        if builtin_type == "bool":
            return type(scalar) is bool
        if builtin_type == "int":
            return type(scalar) is int
        if builtin_type == "str":
            return type(scalar) is str
        return False
    if kind == "sequence":
        if tuple(value.keys()) != ("kind", "builtin_type", "items"):
            return False
        if builtin_type not in ("tuple", "list") or type(value["items"]) is not list:
            return False
        return all(_validate_literal_node(item, allow_scalar_type) for item in value["items"])
    if kind == "mapping":
        if tuple(value.keys()) != ("kind", "builtin_type", "entries"):
            return False
        if builtin_type != "dict" or type(value["entries"]) is not list:
            return False
        for entry in value["entries"]:
            if type(entry) is not dict or tuple(entry.keys()) != ("key", "value"):
                return False
            if not _validate_literal_node(entry["key"], False):
                return False
            if not _validate_literal_node(entry["value"], allow_scalar_type):
                return False
        return True
    if kind == "set":
        if tuple(value.keys()) != ("kind", "builtin_type", "members"):
            return False
        if builtin_type != "set" or type(value["members"]) is not list:
            return False
        return all(_validate_literal_node(item, allow_scalar_type) for item in value["members"])
    return False


def _validate_type_contract(value):
    if type(value) is not list:
        return False
    allowed_types = ("none", "bool", "int", "float", "str", "tuple", "list", "dict", "set")
    for record in value:
        if type(record) is not dict or tuple(record.keys()) != ("path", "builtin_type"):
            return False
        if not _validate_tagged_path(record["path"]):
            return False
        if type(record["builtin_type"]) is not str or record["builtin_type"] not in allowed_types:
            return False
    return bool(value) and value[0]["path"] == []


def _validate_key_order_contract(value):
    if type(value) is not list:
        return False
    for record in value:
        if type(record) is not dict or tuple(record.keys()) != ("path", "keys"):
            return False
        if not _validate_tagged_path(record["path"]) or type(record["keys"]) is not list:
            return False
        if not all(_validate_literal_node(item, False) for item in record["keys"]):
            return False
    return True


def _validate_group_record(group, record, success):
    if type(record) is not dict or tuple(record.keys()) != _GROUP_KEYS:
        return False
    if record["classification"] not in _CLASSIFICATIONS:
        return False
    if record["coverage"] not in ("not_evaluated", "absent", "incomplete", "complete"):
        return False
    categories = record["ast_provenance_categories"]
    if type(categories) is not list or categories != [item for item in _PROVENANCE_ORDER if item in categories]:
        return False
    if len(categories) != len(set(categories)):
        return False
    for key in ("builtin_type_contract", "field_key_order_contract", "literal_value_contract"):
        if type(record[key]) is not dict:
            return False
    if success:
        if record["classification"] != "complete" or record["coverage"] != "complete":
            return False
        if record["authoritative_role"] not in ("evaluator", "publisher", "both"):
            return False
        if tuple(record["builtin_type_contract"].keys()) != _GROUP_LOCATORS[group]:
            return False
        if tuple(record["field_key_order_contract"].keys()) != _GROUP_LOCATORS[group]:
            return False
        if tuple(record["literal_value_contract"].keys()) != _GROUP_LOCATORS[group]:
            return False
        role = record["authoritative_role"]
        blob = record["authoritative_blob"]
        if role == "evaluator" and blob != _BLOB_BY_ROLE["evaluator"]:
            return False
        if role == "publisher" and blob != _BLOB_BY_ROLE["publisher"]:
            return False
        if role == "both" and blob != [_BLOB_BY_ROLE["evaluator"], _BLOB_BY_ROLE["publisher"]]:
            return False
        for locator in _GROUP_LOCATORS[group]:
            if not _validate_type_contract(record["builtin_type_contract"][locator]):
                return False
            if not _validate_key_order_contract(record["field_key_order_contract"][locator]):
                return False
            allow_scalar_type = group == "nested_aggregate_schema_contracts"
            literal = record["literal_value_contract"][locator]
            if not _validate_literal_node(literal, allow_scalar_type):
                return False
            if record["builtin_type_contract"][locator] != _type_records(literal):
                return False
            if record["field_key_order_contract"][locator] != _key_order_records(literal):
                return False
    else:
        if record["authoritative_role"] is not None or record["authoritative_blob"] is not None:
            return False
        if record["builtin_type_contract"] or record["field_key_order_contract"] or record["literal_value_contract"]:
            return False
    return True


def _sanitize_public_result_checks(result):
    _scan_public_limits(result, [0])
    if type(result) is not dict or tuple(result.keys()) != _RESULT_KEYS:
        raise _SanitizationError()
    if type(result["schema_version"]) is not int or result["schema_version"] != 1:
        raise _SanitizationError()
    if result["schema"] != _RESULT_SCHEMA or result["protocol_identifier"] != _PROTOCOL_IDENTIFIER:
        raise _SanitizationError()
    success = result["status"] == "extraction_passed"
    if success:
        if (
            result["terminal_code"] != "G11L_EXTRACTION_PASSED"
            or result["failed_group"] is not None
            or result["classification"] != "complete"
        ):
            raise _SanitizationError()
    else:
        if result["status"] != "extraction_failed" or not result["terminal_code"].startswith("G11L_EXTRACTION_FAILED:"):
            raise _SanitizationError()
        suffix = result["terminal_code"].split(":", 1)[1]
        if suffix not in _CLASSIFICATION_PRECEDENCE[:-1] or result["classification"] != suffix:
            raise _SanitizationError()
        if result["failed_group"] not in _GROUP_ORDER:
            raise _SanitizationError()
    if result["metadata_attestation"] is None or not _validate_metadata_copy(result["metadata_attestation"]):
        raise _SanitizationError()
    if result["group_order"] != list(_GROUP_ORDER):
        raise _SanitizationError()
    if type(result["groups"]) is not dict or tuple(result["groups"].keys()) != _GROUP_ORDER:
        raise _SanitizationError()
    for group in _GROUP_ORDER:
        if not _validate_group_record(group, result["groups"][group], success):
            raise _SanitizationError()
    if not success:
        for group in _GROUP_ORDER:
            record = result["groups"][group]
            if record["classification"] == "not_evaluated" or record["coverage"] == "not_evaluated":
                raise _SanitizationError()
        first_failed = next(
            (group for group in _GROUP_ORDER if result["groups"][group]["classification"] != "complete"),
            None,
        )
        if first_failed != result["failed_group"]:
            raise _SanitizationError()
        if result["groups"][first_failed]["classification"] != result["classification"]:
            raise _SanitizationError()
    if type(result["zero_counts"]) is not dict or tuple(result["zero_counts"].keys()) != _ZERO_KEYS:
        raise _SanitizationError()
    if any(type(value) is not int or value != 0 for value in result["zero_counts"].values()):
        raise _SanitizationError()
    if type(result["false_claims"]) is not dict or tuple(result["false_claims"].keys()) != _FALSE_KEYS:
        raise _SanitizationError()
    if any(type(value) is not bool or value is not False for value in result["false_claims"].values()):
        raise _SanitizationError()
    return result


def _sanitize_public_result(result):
    try:
        return _sanitize_public_result_checks(result)
    except _SanitizationError:
        return None


def extract_frozen_test_provenance(
    evaluator_blob: bytes,
    publisher_blob: bytes,
    metadata_attestation: dict,
    /,
) -> dict:
    metadata = None
    stage = 1
    try:
        wrong_parameter = _validate_argument_types(
            evaluator_blob, publisher_blob, metadata_attestation
        )
        if wrong_parameter is not None:
            return _early_result("argument_type", wrong_parameter, None)
        stage = 2
        metadata = _validate_metadata_attestation(metadata_attestation)
        if metadata is None:
            return _early_result("metadata_identity", "metadata_attestation", None)
        stage = 3
        evaluator_tree = _decode_and_parse_evaluator(evaluator_blob)
        if evaluator_tree is None:
            return _early_result("evaluator_blob_syntax", "evaluator_blob", metadata)
        stage = 4
        publisher_tree = _decode_and_parse_publisher(publisher_blob)
        if publisher_tree is None:
            return _early_result("publisher_blob_syntax", "publisher_blob", metadata)
        stage = 5
        graph = _collect_and_sanitize_candidate_graph(evaluator_tree, publisher_tree)
        if graph is None:
            return _minimal_result("sanitization", metadata)
        stage = 6
        resolved = _resolve_evidence(graph)
        stage = 7
        classified = _classify_all_groups(resolved)
        stage = 8
        pending = _select_semantic_terminal(classified)
        stage = 9
        result = _build_public_result(pending, metadata)
        result = _sanitize_public_result(result)
        if result is None:
            return _minimal_result("sanitization", metadata)
        stage = 10
        return result
    except Exception:
        return _minimal_result("internal", metadata)
