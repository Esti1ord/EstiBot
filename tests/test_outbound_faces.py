"""QQ face labels reach the common sender as native segments, without live I/O."""
import pytest

from qq_hermes_bridge import message_content, outbound
from test_answer_agent import turn
from test_conversation_controller import submit
from test_reply_actions import GROUP
from test_text_sending import scenario, send


def test_face_labels_round_trip_and_keep_surrounding_text():
    text = "笑一个[表情：笑哭][表情：捂脸] 好啦😂"
    parts = outbound.text_segments(text)
    assert parts == [
        {"type": "text", "data": {"text": "笑一个"}},
        {"type": "face", "data": {"id": "182"}},
        {"type": "face", "data": {"id": "264"}},
        {"type": "text", "data": {"text": " 好啦😂"}},
    ]
    assert "".join(p["data"]["text"] if p["type"] == "text"
                   else message_content.expression_text(p) for p in parts) == text
    assert outbound.text_segments("[表情:捂脸]") == [parts[2]]


@pytest.mark.parametrize("text", [
    "普通文字😂", "[表情：未知名字]", "[表情包：笑哭]",
    "[CQ:at,qq=all][CQ:image,file=file:///invented][CQ:face,id=182]",
])
def test_other_text_is_literal(text):
    assert outbound.text_segments(text) == [{"type": "text", "data": {"text": text}}]


def test_unknown_label_before_known_face_is_not_lost():
    assert outbound.text_segments("[表情：未知][表情：笑哭]尾巴") == [
        {"type": "text", "data": {"text": "[表情：未知]"}},
        {"type": "face", "data": {"id": "182"}},
        {"type": "text", "data": {"text": "尾巴"}},
    ]


def test_faces_have_distinct_dedup_keys_even_inside_forward_nodes():
    messages = [outbound.text_segments(t) for t in ("[表情：笑哭]", "[表情：捂脸]", "")]
    assert len({outbound.outbound_key(m) for m in messages}) == 3
    for message in messages[:2]:
        wrapped = outbound.forward_long_reply(message, text="文" * 201, self_id="999")
        assert outbound.is_forward_reply(wrapped)
        assert outbound.outbound_key(wrapped) == outbound.outbound_key(message)


@pytest.mark.parametrize("via_tool", [False, True])
@pytest.mark.parametrize("long", [False, True])
def test_final_and_tool_send_faces_and_keep_readable_history(monkeypatch, via_tool, long):
    body = ("文" * 201 if long else "好了") + "[表情：笑哭][表情：捂脸]"
    output = send(body, end_turn=True) if via_tool else turn(body)
    b, result, sent, _, _, _ = scenario(monkeypatch, [submit(), output])
    assert result["replied"] and len(sent) == 1
    assert outbound.is_forward_reply(sent[0]) is long
    content = sent[0][0]["data"]["content"] if long else sent[0]
    assert [s["data"]["id"] for s in content if s["type"] == "face"] == ["182", "264"]
    assert not any("[表情" in s["data"]["text"] for s in content if s["type"] == "text")
    remembered = [m for m in b.recent_messages_for_group(GROUP) if str(m.get("message_id")) == "601"]
    assert remembered[-1]["text"] == body


def test_quote_rejection_retry_preserves_faces(monkeypatch):
    _, result, sent, _, _, _ = scenario(monkeypatch,
        [submit(), send("好呀[表情：笑哭]", reply_to="m1", end_turn=True)],
        transport=lambda n: {"status": "failed", "retcode": 100} if n == 1 else
                            {"status": "ok", "data": {"message_id": 602}})
    assert result["replied"] and len(sent) == 2
    assert any(s["type"] == "reply" for s in sent[0])
    assert not any(s["type"] == "reply" for s in sent[1])
    assert all({"type": "face", "data": {"id": "182"}} in message for message in sent)
