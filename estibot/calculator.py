"""Bounded numeric expression evaluator with allowlisted STEM functions."""
from __future__ import annotations

import ast
from decimal import Context, Decimal, DecimalException, Inexact, localcontext
import json
import math


MAX_EXPRESSION_CHARS = 512
_CONSTANTS = {
    "pi": Decimal("3.141592653589793238462643383279502884197"),
    "e": Decimal("2.718281828459045235360287471352662497757"),
}
_AGGREGATES = {"min", "max", "sum", "mean"}
_ARITIES = {
    "abs": (1,), "round": (1, 2), "sqrt": (1,), "exp": (1,), "ln": (1,),
    "log10": (1,), "log2": (1,), "log": (1, 2), "sin": (1,), "cos": (1,),
    "tan": (1,), "factorial": (1,), "comb": (2,), "perm": (2,),
}


def _integer(value):
    if value != value.to_integral_value():
        raise ValueError("invalid_expression")
    return int(value)


def _call(name, args, context):
    first = args[0]
    if name == "min":
        return min(args)
    if name == "max":
        return max(args)
    if name in ("sum", "mean"):
        total = sum(args)
        return total if name == "sum" else total / len(args)
    if name == "abs":
        return first.copy_abs()
    if name == "round":
        digits = _integer(args[1]) if len(args) == 2 else 0
        if not -28 <= digits <= 28:
            raise ValueError("invalid_expression")
        if first.as_tuple().exponent >= -digits or not first:
            return first
        with localcontext() as rounding:
            rounding.prec = max(context.prec, first.adjusted() + digits + 2)
            result = round(first, digits)
            if rounding.flags[Inexact]:
                context.flags[Inexact] = True
            return result
    if name == "sqrt":
        if first < 0:
            raise ValueError("invalid_expression")
        return first.sqrt()
    if name == "exp":
        if first.copy_abs() > 235:
            raise ValueError("result_out_of_range")
        return first.exp()
    if name in ("ln", "log", "log2", "log10"):
        if first <= 0 or (len(args) == 2 and (args[1] <= 0 or args[1] == 1)):
            raise ValueError("invalid_expression")
        if name == "log10":
            return first.log10()
        if name == "log2" or len(args) == 2:
            base = Decimal(2) if name == "log2" else args[1]
            return first.ln() / base.ln()
        return first.ln()
    if name in ("sin", "cos", "tan"):
        if first.copy_abs() > Decimal("1e9"):
            raise ValueError("result_out_of_range")
        angle = float(first)
        if name == "tan" and abs(math.cos(angle)) < 1e-15:
            raise ValueError("result_out_of_range")
        context.flags[Inexact] = True
        return Decimal(str({"sin": math.sin, "cos": math.cos, "tan": math.tan}[name](angle)))
    numbers = [_integer(arg) for arg in args]
    if min(numbers) < 0:
        raise ValueError("invalid_expression")
    if max(numbers) > (200 if name == "factorial" else 500):
        raise ValueError("result_out_of_range")
    return Decimal({"factorial": math.factorial, "comb": math.comb, "perm": math.perm}[name](*numbers))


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
            elif isinstance(node, ast.Name) and node.id in _CONSTANTS:
                value = +_CONSTANTS[node.id]
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
                name, arguments = node.func.id, node.args
                argument_depth = depth + 1
                if name in _AGGREGATES:
                    if len(arguments) == 1 and isinstance(arguments[0], (ast.List, ast.Tuple)):
                        arguments = arguments[0].elts
                        argument_depth += 1
                    if not 1 <= len(arguments) <= 64:
                        raise ValueError("invalid_expression")
                elif name not in _ARITIES:
                    raise ValueError("unsupported_expression")
                elif len(arguments) not in _ARITIES[name]:
                    raise ValueError("invalid_expression")
                value = _call(name, [evaluate(arg, argument_depth) for arg in arguments], context)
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
            rendered = format(result, "f") if result else "0"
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
