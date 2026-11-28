"""Bounded decimal arithmetic; no eval, names, calls, storage or external I/O."""
from __future__ import annotations

import ast
from decimal import Context, Decimal, DecimalException, Inexact, localcontext
import json


MAX_EXPRESSION_CHARS = 512


def calculate(expression: object) -> str:
    def failure(code):
        return json.dumps({"ok": False, "error": code})

    if type(expression) is not str or not expression.strip() or len(expression) > MAX_EXPRESSION_CHARS:
        return failure("invalid_expression")
    expression = expression.strip()
    try:
        tree = ast.parse(expression, mode="eval")
        if sum(1 for _ in ast.walk(tree)) > 128:
            return failure("expression_too_complex")

        def evaluate(node, depth=0):
            if depth > 32:
                raise ValueError("expression_too_complex")
            if isinstance(node, ast.Constant) and type(node.value) in (int, float):
                value = Decimal(ast.get_source_segment(expression, node))
            elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
                value = evaluate(node.operand, depth + 1)
                if isinstance(node.op, ast.USub):
                    value = -value
            elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)):
                left, right = evaluate(node.left, depth + 1), evaluate(node.right, depth + 1)
                if isinstance(node.op, ast.Add):
                    value = left + right
                elif isinstance(node.op, ast.Sub):
                    value = left - right
                elif isinstance(node.op, ast.Mult):
                    value = left * right
                elif isinstance(node.op, ast.Pow):
                    if right != right.to_integral_value():
                        raise ValueError("unsupported_expression")
                    exp = int(right)
                    if abs(exp) > 1000:
                        raise ValueError("result_out_of_range")
                    if not left and exp < 0:
                        raise ValueError("division_by_zero")
                    value = left ** exp
                else:
                    if not right:
                        raise ValueError("division_by_zero")
                    value = left / right
            else:
                raise ValueError("unsupported_expression")
            if not value.is_finite() or value.copy_abs() > Decimal("1e100") or (value and value.copy_abs() < Decimal("1e-100")):
                raise ValueError("result_out_of_range")
            return value

        with localcontext(Context(prec=34)) as context:
            context.clear_flags()
            result = evaluate(tree.body)
            rendered = format(result, "f")
            if "." in rendered:
                rendered = rendered.rstrip("0").rstrip(".")
            return json.dumps({"ok": True, "expression": expression,
                               "result": "0" if not result else rendered,
                               "rounded": bool(context.flags[Inexact])}, ensure_ascii=False)
    except ValueError as error:
        code = error.args[0] if error.args else ""
        return failure(code if code in {"expression_too_complex", "unsupported_expression",
                                       "division_by_zero", "result_out_of_range"} else "invalid_expression")
    except (SyntaxError, DecimalException, RecursionError, OverflowError):
        return failure("invalid_expression")
