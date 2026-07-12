import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
RAW_TARGET = "887766551"
RAW_ALLOWED = "887766552"
RAW_PID = "99887766"


@pytest.mark.parametrize(
    "statement",
    [
        f"import os; os.getpid=lambda: {RAW_PID}; import qq_hermes_bridge.runtime as m; m.LOG_FILE=__import__('pathlib').Path(os.environ['PRIVACY_LOG_FILE']); m.log({{'type':'probe','group_id':{RAW_TARGET},'nested':{{'thread_id':{RAW_PID}}}}})",
        f"import os, importlib.util; os.getpid=lambda: {RAW_PID}; p='bridge.py'; s=importlib.util.spec_from_file_location('fresh_bridge_privacy', p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); m.LOG_FILE=__import__('pathlib').Path(os.environ['PRIVACY_LOG_FILE']); m.log({{'type':'probe','targetGroupId':{RAW_TARGET},'nested':{{'process_id':{RAW_PID}}}}})",
    ],
)
def test_fresh_runtime_and_bridge_exec_imports_emit_identifier_free_startup(tmp_path, statement):
    stats_file = tmp_path / "runtime.jsonl"
    log_file = tmp_path / "bridge.jsonl"
    env = os.environ.copy()
    env.update(
        {
            "TARGET_GROUP_ID": RAW_TARGET,
            "GROUP_IDS": f"{RAW_TARGET},{RAW_ALLOWED}",
            "GROUP_LIST_FILE": str(tmp_path / "missing-groups.txt"),
            "RUNTIME_STATS_ENABLED": "true",
            "RUNTIME_STATS_FILE": str(stats_file),
            "PRIVACY_LOG_FILE": str(log_file),
            "PROMETHEUS_ENABLED": "false",
            "PROMETHEUS_INCLUDE_GROUP_ID_LABEL": "false",
            "CONTEXT_PERSIST_ENABLED": "false",
            "PYTEST_CURRENT_TEST": "",
        }
    )

    completed = subprocess.run(
        [sys.executable, "-c", statement],
        cwd=ROOT,
        env=env,
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )

    rendered = completed.stdout + completed.stderr + stats_file.read_text(encoding="utf-8") + log_file.read_text(encoding="utf-8")
    assert RAW_TARGET not in rendered
    assert RAW_ALLOWED not in rendered
    assert RAW_PID not in rendered
    records = [json.loads(line)["event"] for line in stats_file.read_text(encoding="utf-8").splitlines()]
    startup = next(record for record in records if record.get("stat") == "bridge_start")
    assert startup["target_group_configured"] is True
    assert startup["allowed_group_count"] == 2
    assert not {"pid", "target_group_id", "group_id", "allowed_group_ids"}.intersection(startup)
