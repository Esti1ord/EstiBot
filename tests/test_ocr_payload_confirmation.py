import hashlib
import json

from qq_hermes_bridge import (
    media,
    ocr_payload_benchmark as phase7,
    ocr_payload_confirmation as confirmation,
)


def expected_response(fixture):
    values = {
        "chinese_small_text": "桂花计划 今晚八点 东门集合 LOTUS-826",
        "tall_chat_panel": "CHAT-412 NOVA-638 ECHO-275 WAVE-904 chat messages",
        "bar_chart": "bar chart green ALPHA 72 taller orange BETA 45",
        "rotated_notice": "rotated TILT-531 left and ANGLE-764 right",
        "icon_grid": "GRID-246 red triangle upper left purple star lower right",
        "receipt_table": "receipt table 桂花茶 18.50 山泉水 20.00 合计 38.50 RECEIPT-690",
    }
    return values[fixture]


def test_fixture_bank_is_disjoint_deterministic_and_bounded():
    phase7_tokens = {
        token
        for fixture in phase7.FIXTURES.values()
        for token in fixture.required_tokens
    }
    assert {fixture.seed for fixture in confirmation.FIXTURES.values()}.isdisjoint(
        {fixture.seed for fixture in phase7.FIXTURES.values()}
    )
    assert all(
        expected not in phase7_tokens
        for fixture in confirmation.FIXTURES.values()
        for expected in fixture.required_text
    )

    for fixture_name in confirmation.FIXTURE_ORDER:
        first = confirmation.build_fixture(fixture_name)
        second = confirmation.build_fixture(fixture_name)
        assert hashlib.sha256(first.content).digest() == hashlib.sha256(second.content).digest()
        prepared = confirmation.prepare_conditions(first)
        assert tuple(prepared) == confirmation.CONDITION_ORDER
        for condition_name, item in prepared.items():
            condition = confirmation.CONDITIONS[condition_name]
            assert item.status == "ok"
            assert item.width * item.height <= condition.max_output_pixels
            assert item.output_bytes <= condition.max_output_bytes


def test_schedule_is_fixed_and_alternating():
    schedule = confirmation.call_schedule()

    assert len(schedule) == 24
    assert schedule[:4] == (
        ("chinese_small_text", 0, "D0"),
        ("chinese_small_text", 0, "D1"),
        ("chinese_small_text", 1, "D1"),
        ("chinese_small_text", 1, "D0"),
    )
    assert sum(1 for _, _, item in schedule if item == "D0") == 12
    assert sum(1 for _, _, item in schedule if item == "D1") == 12


def test_confirmation_passes_only_when_control_relative_and_floors_hold():
    def invoke(_provider, prepared, fixture, condition, repeat):
        del repeat
        duration = 1000 if condition == "D0" else 780
        return (
            media.MediaRecognition(
                index=prepared.ref.index,
                type=prepared.ref.type,
                status="ok",
                text=expected_response(fixture),
                provider="private-provider",
            ),
            duration,
        )

    result = confirmation.run_confirmation(object(), invoker=invoke)

    assert result["status"] == "confirmation_passed"
    assert result["selected_condition"] == "D1"
    assert result["branch_terminated"] is False
    assert result["conditions"]["D1"]["gate_passed"] is True
    assert result["conditions"]["D1"]["per_fixture_noninferior"] is True
    assert result["conditions"]["D1"]["payload_reduction_vs_d0"] >= 0.50
    assert result["conditions"]["D1"]["paired_median_latency_reduction_vs_d0"] >= 0.10
    rendered = phase7.canonical_bytes(result).decode()
    assert "private-provider" not in rendered
    assert "桂花计划" not in rendered
    assert "LOTUS-826" not in rendered


def test_one_fixture_text_regression_fails_and_terminates_branch():
    def invoke(_provider, prepared, fixture, condition, repeat):
        del repeat
        text = expected_response(fixture)
        if fixture == "receipt_table" and condition == "D1":
            text = text.replace("RECEIPT-690", "")
        duration = 1000 if condition == "D0" else 750
        return (
            media.MediaRecognition(
                index=prepared.ref.index,
                type=prepared.ref.type,
                status="ok",
                text=text,
            ),
            duration,
        )

    result = confirmation.run_confirmation(object(), invoker=invoke)

    assert result["status"] == "confirmation_gate_failed"
    assert result["selected_condition"] == "none"
    assert result["branch_terminated"] is True
    assert result["conditions"]["D1"]["gate_passed"] is False
    assert result["conditions"]["D1"]["per_fixture_noninferior"] is False


def test_offline_result_is_zero_call_and_content_free():
    first = confirmation.offline_result()
    second = confirmation.offline_result()

    assert first == second
    assert first["provider_calls"] == 0
    assert first["network_calls"] == 0
    assert first["onebot_calls"] == 0
    assert first["qq_send_calls"] == 0
    rendered = phase7.canonical_bytes(first).decode()
    assert "桂花计划" not in rendered
    assert "LOTUS-826" not in rendered
    assert "api_key" not in rendered
    assert "base_url" not in rendered


def test_cli_live_gate_failure_and_unknown_error_are_safe(monkeypatch, capsys):
    monkeypatch.setattr(
        confirmation,
        "run_live",
        lambda: {
            "schema": confirmation.SCHEMA,
            "status": "confirmation_gate_failed",
            "mode": "live",
        },
    )
    assert confirmation.main(["--live"]) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "confirmation_gate_failed"

    def fail():
        raise RuntimeError("PRIVATE endpoint response")

    monkeypatch.setattr(confirmation, "offline_result", fail)
    assert confirmation.main([]) == 2
    rendered = capsys.readouterr().out
    assert json.loads(rendered)["status"] == "confirmation_error:unknown"
    assert "PRIVATE" not in rendered
