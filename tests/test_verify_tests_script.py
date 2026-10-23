"""Same-invocation evidence must never hide failures behind a baseline/cache."""
import json
from pathlib import Path
import runpy
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/verify-tests.py"
summarize = runpy.run_path(str(SCRIPT))["summarize"]


def test_summary_classifies_exact_identities_and_collection_errors(tmp_path):
    xml = tmp_path / "result.xml"
    xml.write_text('''<testsuites><testsuite tests="4">
      <testcase classname="tests.test_research" name="test_locked"><failure>ignored details</failure></testcase>
      <testcase classname="tests.test_product" name="test_locked"><failure/></testcase>
      <testcase classname="tests.test_product" name="test_ok"/>
      <testcase classname="" name="tests/test_import.py"><error/></testcase>
    </testsuite></testsuites>''')
    result = summarize(xml, {"tests.test_research::test_locked"})
    assert result["counts"] == {"passed": 1, "failure": 2, "error": 1, "skipped": 0}
    assert result["known_research_failed"] == ["tests.test_research::test_locked"]
    assert result["unexpected_failed"] == ["tests.test_product::test_locked"]
    assert result["errors"] == ["::tests/test_import.py"]
    assert result["totals_match"] is True
    assert "ignored details" not in json.dumps(result)


def test_summary_detects_incomplete_accounting_and_does_not_assume_known_failed(tmp_path):
    xml = tmp_path / "result.xml"
    xml.write_text('<testsuites><testsuite tests="2"><testcase classname="tests.test_research" name="test_locked"/></testsuite></testsuites>')
    result = summarize(xml, {"tests.test_research::test_locked"})
    assert result["totals_match"] is False
    assert result["known_research_failed"] == []
    assert result["known_research_observed"] == ["tests.test_research::test_locked"]


def test_cli_retains_real_pytest_failure_and_fixed_synthetic_environment(tmp_path, monkeypatch):
    case = tmp_path / "test_invented_failure.py"
    case.write_text('import os\ndef test_invented():\n    assert os.environ["TARGET_GROUP_ID"] == "101"\n    assert os.environ["GROUP_IDS"] == "101,202"\n    assert False, "invented assertion"\n')
    output = tmp_path / "evidence"
    monkeypatch.setenv("TARGET_GROUP_ID", "202")
    monkeypatch.setenv("PYTEST_ADDOPTS", "--collect-only")
    child = subprocess.run([sys.executable, str(SCRIPT), "--output-dir", str(output), str(case)], capture_output=True, text=True)
    assert child.returncode == 1
    result = json.loads((output / "result.json").read_text())
    assert result["pytest_exit_code"] == 1
    assert result["counts"]["failure"] == 1
    assert len(result["unexpected_failed"]) == 1
    assert result["totals_match"] is True
    manifest = json.loads((output / "manifest.json").read_text())
    assert manifest["synthetic_env"] == {"GROUP_IDS": "101,202", "TARGET_GROUP_ID": "101"}
    assert "PYTEST_ADDOPTS" not in json.dumps(manifest)
    assert "invented assertion" in (output / "pytest.log").read_text()
