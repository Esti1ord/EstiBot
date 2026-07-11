import ast
import os
from pathlib import Path
import subprocess
import sys
import textwrap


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
    assert "ModelVisionProvider" not in package_text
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


def test_runtime_imports_without_dotenv_or_hermes_environment(tmp_path):
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("HERMES_")
    }
    env.update(
        {
            "PYTHONPATH": str(ROOT),
            "GROUP_IDS": "975805598,1079839771",
            "PRIMARY_MODEL": "text-model",
            "PRIMARY_MODEL_PROVIDER": "openai_compatible",
            "PRIMARY_MODEL_BASE_URL": "https://provider.invalid/v1",
            "PRIMARY_MODEL_API_KEY_ENV": "TEST_TEXT_KEY",
            "TEST_TEXT_KEY": "local-test-value",
            "PRIMARY_IMAGE_MODEL": "vision-model",
            "PRIMARY_IMAGE_MODEL_PROVIDER": "openai_compatible",
            "PRIMARY_IMAGE_MODEL_BASE_URL": "https://provider.invalid/v1",
            "PRIMARY_IMAGE_MODEL_API_KEY_ENV": "TEST_VISION_KEY",
            "TEST_VISION_KEY": "local-test-value",
            "OCR_ENABLED": "true",
            "OCR_EXTERNAL_PROVIDER_ALLOWED": "true",
        }
    )
    runtime_path = PACKAGE_ROOT / "runtime.py"
    synthetic_path = tmp_path / "qq_hermes_bridge" / "runtime.py"
    code = textwrap.dedent(
        f"""
        import runpy
        from pathlib import Path
        state = runpy.run_path({str(runtime_path)!r}, init_globals={{"_RUNTIME_PATH": Path({str(synthetic_path)!r})}})
        assert state["BASE_DIR"] == Path({str(tmp_path)!r})
        assert not (state["BASE_DIR"] / ".env").exists()
        assert state["primary_text_http_config_for_group"]()["model"] == "text-model"
        runtime_globals = state["generate_text_result"].__globals__
        runtime_globals["run_text_http_result"] = lambda prompt, **kwargs: {{"ok": True, "text": "independent", "reason": ""}}
        generated = state["generate_text_result"]("local prompt", purpose="isolation_test")
        assert generated == {{"ok": True, "text": "independent", "reason": ""}}
        provider = state["build_ocr_provider"]()
        assert provider.name == "openai_compatible"
        assert provider.model == "vision-model"
        """
    )

    completed = subprocess.run(
        [sys.executable, "-c", code],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
