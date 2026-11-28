from qq_hermes_bridge import reply_processing


def test_direct_reply_success_result_includes_queue():
    result = reply_processing.direct_reply_success_result(
        trigger="reply_to_bot",
        queue_remaining=2,
    )

    assert result == {
        "ok": True,
        "replied": True,
        "trigger": "reply_to_bot",
        "queue_remaining": 2,
    }


def test_direct_reply_duplicate_and_send_failure_results():
    duplicate = reply_processing.direct_reply_duplicate_result(trigger="at", queue_remaining=1)
    assert duplicate == {
        "ok": True,
        "replied": False,
        "trigger": "at",
        "ignored": "duplicate_outbound",
        "queue_remaining": 1,
    }

    failed = reply_processing.direct_reply_send_failed_result(
        trigger="at",
        response={"status": "failed"},
    )
    assert failed == {
        "ok": False,
        "replied": False,
        "trigger": "at",
        "error": "send_failed",
        "response": {"status": "failed"},
    }


def test_direct_reply_generation_failure_notice_result():
    failed = reply_processing.direct_reply_generation_failed_result(
        trigger="at",
        reason="direct_model_empty",
        queue_remaining=2,
        failure_notice_sent=True,
        response={"ok": True},
    )
    assert failed == {
        "ok": False,
        "replied": False,
        "trigger": "at",
        "error": "direct_model_empty",
        "generation_failed": True,
        "failure_notice_sent": True,
        "queue_remaining": 2,
        "response": {"ok": True},
    }
