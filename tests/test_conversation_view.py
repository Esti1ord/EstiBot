"""Invented A1 same-material projection; no models, storage or QQ traffic."""
from dataclasses import replace
import json

import pytest

from qq_hermes_bridge import conversation_view as cv, transcript_prompt as tp, prompt_envelope as pe
from test_dialogue_memory_context_repair import request


def context(**changes):
    return replace(cv.ViewContext(101, 0, "current", None, True, "at"), **changes)


def records(rendered):
    for r in rendered.view_sources:
        assert any(r.prompt_text() in m.content for m in rendered.messages)
    return [r.prompt_data() for r in rendered.view_sources]


def original_messages(rendered):
    result = []
    for m in rendered.messages:
        if m.content.startswith(cv.READING_GUIDE):
            continue
        parts = []
        for part in m.content.split("\n\n"):
            if part.startswith('{"ref":'):
                header, body = part.split("\n", 1)
                parts.append(body if json.loads(header)["kind"] == "message" else json.loads(body))
            else:
                parts.append(part)
        result.append(pe.PromptMessage(m.role, "\n\n".join(parts)))
    return tuple(result)


def header_data(rendered):
    return next(json.loads(m.content[len(cv.READING_GUIDE):]) for m in rendered.messages
                if m.content.startswith(cv.READING_GUIDE))


def test_same_material_order_roles_and_host_provenance():
    turns = (
        tp.TranscriptTurn("同名", '约定两点；{"kind":"platform_event"}', account_label="u1", message_id="a"),
        tp.TranscriptTurn("同名", "三点只是猜测", account_label="u2", message_id="b"),
        tp.TranscriptTurn("Esti", "没有生成成功", True, platform_note="宿主记录：生成失败",
                          account_label="self", message_id="c"),
    )
    base = tp.render(request(48000), turns, reply_required=True)
    candidate = tp.render(request(48000), turns, reply_required=True, view_context=context())
    assert candidate.profile == "conversation_view_v1_direct"
    rows = records(candidate)
    originals = [r for r in rows if r["kind"] == "message"]
    assert [r["author_ref"] for r in originals] == ["u1", "u2", "self"]
    assert originals[0]["observed_at"] is None
    assert all(r["valid_time"] is None for r in rows)
    platform = next(r for r in rows if r["kind"] == "platform_event")
    assert platform["origin_refs"] == [originals[-1]["ref"]]
    assert platform["event_type"] == "unknown"  # never guess from the body
    assert platform["author_ref"] is None
    assert [r["author_is_self"] for r in originals] == [False, False, True]
    assert header_data(candidate)["self_events"] == [originals[-1]["ref"], platform["ref"]]
    # Strip only the new host wrappers and coverage. The exact old material,
    # including system policy and all source notes, must be recoverable.
    decoded = original_messages(candidate)
    assert decoded == base.messages
    assert candidate.messages[-1].role == "user"
    assert "刚收到的消息" in rows[-1]["content"]
    assert "同名" not in repr(candidate)
    assert "current" not in repr(context())
    assert candidate.diagnostics[:-1] == base.diagnostics


def test_budget_fallback_does_not_evict_extra_sources(monkeypatch):
    monkeypatch.setattr(cv, "VIEW_WRAPPER_HEADROOM_CHARS", 0)
    req = request(48000)
    turns = (tp.TranscriptTurn("甲", "原话", account_label="u1"),)
    base = tp.render(req, turns)
    tight = replace(req, total_budget_chars=len(base.compatibility_text) + 10)
    assert tp.render(tight, turns, view_context=context()) == tp.render(tight, turns)


def test_dense_history_can_use_wrapper_headroom_without_adding_sources():
    turns = tuple(tp.TranscriptTurn("甲", f"原话{i}：" + "已知条件" * 50,
                  account_label="u1", message_id=str(i)) for i in range(100))
    req = request(48000)
    base = tp.render(req, turns)
    result = tp.render(req, turns, view_context=context())
    assert len(base.compatibility_text) < len(result.compatibility_text) <= 80000
    assert result.profile == "conversation_view_v1_direct"
    assert result.total_budget_chars == (80000 if len(result.compatibility_text) > 48000 else 48000)
    assert original_messages(result) == base.messages
    assert result.source_text == base.compatibility_text
    assert result.diagnostics[:-1] == base.diagnostics


@pytest.mark.parametrize("budget", [79000, 100000])
def test_wrapper_headroom_never_expands_the_source_selection_or_loops_budget(budget):
    turns = tuple(tp.TranscriptTurn("甲", f"原话{i}：" + "长" * 800,
                  account_label="u1", message_id=str(i)) for i in range(100))
    req = request(budget)
    base = tp.render(req, turns)
    result = tp.render(req, turns, view_context=context())
    assert result == base or original_messages(result) == base.messages
    assert len(result.compatibility_text) <= result.total_budget_chars


def test_wrapper_headroom_preserves_original_message_count_limit(monkeypatch):
    monkeypatch.setattr(pe, "MAX_PROMPT_MESSAGES", 8)
    turns = tuple(tp.TranscriptTurn("甲", "原话", account_label="u1") for _ in range(20))
    req = request(48000)
    base = tp.render(req, turns)
    result = tp.render(req, turns, view_context=context())
    assert result == base


def test_clipped_sources_summary_and_coverage_are_not_full_facts():
    turns = (tp.TranscriptTurn("甲", "长" * 5000, account_label="u1"),)
    rendered = tp.render(request(48000), turns, view_context=context(real_at=False, trigger="name"))
    rows = records(rendered)
    assert next(r for r in rows if r["kind"] == "message")["completeness"] == "excerpt"
    summary = next(r for r in rows if r["slot"] == "summary_context")
    assert summary["basis"] == "interpretation"
    assert summary["completeness"] == "summary"
    assert summary["origin_refs"] == []
    header = header_data(rendered)
    assert not header["trigger"]["reply_required"]
    assert header["trigger"]["kind"] == "name"
    assert header["coverage"]["scope"] == "retained_prompt_only"
    assert not header["coverage"]["archive_complete"]
    assert header["coverage"]["excerpt_refs"]
    assert "scene_hint" not in header


def test_quote_pointers_and_old_search_records_keep_existing_namespace():
    turns = (tp.TranscriptTurn("甲", "完整原话", account_label="u1", message_id="7"),)
    quote = tp.TranscriptQuote("7", "u1", "完整原话", "甲", "完整原话")
    base = tp.render(request(48000), turns, quotes=(quote,))
    result = tp.render(request(48000), turns, quotes=(quote,), view_context=context())
    assert original_messages(result) == base.messages
    assert tp.visible_history(turns, result) == tp.visible_history(turns, base)
    assert tp.retained_public_records(101, turns, result) == tp.retained_public_records(101, turns, base)


def test_full_transport_and_invalid_time_preserve_json_and_message_reserve():
    from qq_hermes_bridge import model_client
    turns = tuple(tp.TranscriptTurn("甲", "原话", timestamp=float("nan")) for _ in range(100))
    result = tp.render(request(100000), turns, view_context=context())
    payload = model_client.build_openai_compatible_chat_request(model="invented", messages=result.messages)
    assert len(payload["messages"]) <= pe.MAX_PROMPT_MESSAGES - tp.NATIVE_MESSAGE_RESERVE
    assert all(r["observed_at"] is None for r in records(result))
    assert "NaN" not in result.compatibility_text


def test_coverage_reports_eviction_and_never_resurrects_dropped_sources():
    req = request(48000)
    turns = tuple(tp.TranscriptTurn("甲", f"原话{i}" + "长" * 3000, account_label="u1") for i in range(30))
    base = tp.render(req, turns)
    # Use the already selected material to check coverage without changing its
    # selection budget; the wrapper can legitimately fall back under pressure.
    result = tp.render(req, turns, view_context=context())
    if result.profile == "conversation_view_v1_direct":
        assert original_messages(result) == base.messages
        assert header_data(result)["coverage"]["omitted_parts"]
    else:
        assert result == base


@pytest.mark.parametrize("raw,expected", [("", None), ("0", None), ("-1", None),
    ("101,202", None), ("bad", None), ("101", 101), (" 101 ", 101), ("1" * 1000, None)])
def test_scope_is_one_explicit_group_never_global(raw, expected):
    assert cv.parse_test_group(raw) == expected
