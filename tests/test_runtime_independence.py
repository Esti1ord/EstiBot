import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_ROOT = ROOT / "qq_hermes_bridge"


def _package_sources() -> dict[Path, str]:
    return {
        path: path.read_text(encoding="utf-8")
        for path in PACKAGE_ROOT.glob("*.py")
    }


def _imported_module_names(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".", 1)[0])
    return names


def test_runtime_has_no_hermes_process_or_session_access():
    sources = _package_sources()
    imported_modules = {
        module_name
        for source in sources.values()
        for module_name in _imported_module_names(ast.parse(source))
    }
    package_text = "\n".join(sources.values())

    assert "subprocess" not in imported_modules
    assert "sqlite3" not in imported_modules
    assert "HERMES_BIN" not in package_text
    assert "HERMES_HOME" not in package_text
    assert "/.hermes" not in package_text
    assert "hermes_runtime" not in package_text
    assert "HermesVisionProvider" not in package_text
    assert not (PACKAGE_ROOT / "hermes_runtime.py").exists()


def test_runtime_text_generation_is_http_only_even_for_auto_compat_value():
    runtime_path = PACKAGE_ROOT / "runtime.py"
    runtime_text = runtime_path.read_text(encoding="utf-8")
    runtime_tree = ast.parse(runtime_text)
    function = next(
        node
        for node in runtime_tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "text_model_http_only"
    )

    assert len(function.body) == 2
    assert isinstance(function.body[0], ast.Expr)
    assert isinstance(function.body[0].value, ast.Constant)
    assert isinstance(function.body[1], ast.Return)
    assert isinstance(function.body[1].value, ast.Constant)
    assert function.body[1].value.value is True
    assert 'transport="cli"' not in runtime_text
