import pytest

from qq_hermes_bridge import text_utils


@pytest.mark.parametrize("assignment", ["密码：samplePassword", "验证码=123456", "口令:sampleCode"])
def test_redact_secrets_removes_chinese_credential_assignments(assignment):
    assert text_utils.redact_secrets(f"前缀 {assignment} 后缀") == "前缀 [REDACTED] 后缀"
