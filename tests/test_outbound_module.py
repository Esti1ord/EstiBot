from collections import deque

import httpx
import pytest

from qq_hermes_bridge import outbound


def test_send_group_msg_succeeded_rejects_errors_bad_status_and_retcode():
    assert outbound.send_group_msg_succeeded({"status": "ok", "retcode": 0})
    assert outbound.send_group_msg_succeeded({"retcode": "0"})
    assert not outbound.send_group_msg_succeeded({"error": "ConnectError"})
    assert not outbound.send_group_msg_succeeded({"status": "failed", "retcode": 0})
    assert not outbound.send_group_msg_succeeded({"status": "ok", "retcode": 100})
    assert not outbound.send_group_msg_succeeded(None)


@pytest.mark.parametrize("data", [
    {}, {"status_code": 200}, {"status_code": 502, "text": "Bad Gateway"},
    {"status_code": "200", "status": "ok"}, {"status_code": 200.0, "status": "ok"},
    {"status_code": None, "retcode": 0}, {"status_code": 300, "data": {}},
])
def test_send_success_requires_valid_http_status_and_protocol_evidence(data):
    assert not outbound.send_group_msg_succeeded(data)


@pytest.mark.parametrize("data", [
    {"status": "ok"}, {"retcode": 0}, {"status_code": 299, "data": {"message_id": 1}},
])
def test_send_success_accepts_each_kind_of_protocol_evidence(data):
    assert outbound.send_group_msg_succeeded(data)


@pytest.mark.anyio
@pytest.mark.parametrize("status_code", [400, 502, 503, 504])
@pytest.mark.parametrize("body", [{"data": {}}, {"status": "failed", "retcode": 100}])
async def test_send_preserves_http_failure_even_with_a_json_body(status_code, body):
    result = await outbound.send_group_msg(
        123, "hello", onebot_http_url="http://onebot.local",
        transport=httpx.MockTransport(lambda request: httpx.Response(status_code, json=body)),
    )
    assert result == {**body, "status_code": status_code}
    assert not outbound.send_group_msg_succeeded(result)
    assert outbound.definitely_rejected(result) == (status_code == 400 and "retcode" in body)



def test_cq_reply_helpers_escape_parameters_and_wrap_message():
    assert outbound.cq_escape_param("a&b[c],d") == "a&amp;b&#91;c&#93;&#44;d"
    assert outbound.cq_reply_segment("abc,123") == "[CQ:reply,id=abc&#44;123]"
    assert outbound.reply_to_message("你好", "42") == "[CQ:reply,id=42]你好"


def test_reply_to_message_keeps_plain_text_without_message_id():
    assert outbound.cq_reply_segment("") == ""
    assert outbound.reply_to_message("你好", "") == "你好"


def test_duplicate_outbound_ignores_whitespace_and_expires_by_window():
    buckets = {}

    assert not outbound.is_recent_duplicate_outbound(1, "你好 世界", recent_by_group=buckets, now=100.0, window=30.0)
    outbound.remember_successful_outbound(1, "你好 世界", recent_by_group=buckets, now=100.0, window=30.0)
    assert outbound.is_recent_duplicate_outbound(1, "你好世界", recent_by_group=buckets, now=101.0, window=30.0)
    assert not outbound.is_recent_duplicate_outbound(1, "你好世界", recent_by_group=buckets, now=131.1, window=30.0)
    assert isinstance(buckets[1], deque)


def test_duplicate_check_does_not_record_failed_or_unattempted_send():
    buckets = {}

    assert not outbound.is_recent_duplicate_outbound(1, "没发出去", recent_by_group=buckets, now=100.0, window=30.0)
    assert not outbound.is_recent_duplicate_outbound(1, "没发 出去", recent_by_group=buckets, now=101.0, window=30.0)


def test_scoped_duplicate_outbound_allows_same_short_reply_to_distinct_interactions():
    buckets = {}

    outbound.remember_successful_outbound(1, "好", recent_by_group=buckets, now=100.0, window=30.0, scope="turn-a")
    assert outbound.is_recent_duplicate_outbound(1, "好", recent_by_group=buckets, now=101.0, window=30.0, scope="turn-a")
    assert not outbound.is_recent_duplicate_outbound(1, "好", recent_by_group=buckets, now=101.0, window=30.0, scope="turn-b")


@pytest.mark.anyio
async def test_send_group_msg_posts_json_and_auth_header():
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"status": "ok", "retcode": 0})

    data = await outbound.send_group_msg(
        123,
        "hello",
        onebot_http_url="http://onebot.local",
        access_token="token",
        transport=httpx.MockTransport(handler),
    )

    assert data == {"status": "ok", "retcode": 0}
    assert requests[0].url == "http://onebot.local/send_group_msg"
    assert requests[0].headers["authorization"] == "Bearer token"
    assert requests[0].read() == b'{"group_id":123,"message":"hello"}'


@pytest.mark.anyio
async def test_send_group_msg_returns_text_when_response_is_not_json():
    data = await outbound.send_group_msg(
        123,
        "hello",
        onebot_http_url="http://onebot.local",
        access_token="",
        transport=httpx.MockTransport(lambda request: httpx.Response(502, text="bad gateway")),
    )

    assert data == {"status_code": 502, "text": "bad gateway"}
