"""Synthetic test helpers for exercising glm_group_reply and controller workflows offline."""
from __future__ import annotations

import asyncio
from copy import deepcopy
from dataclasses import asdict, dataclass, replace
import json
from pathlib import Path
import re
import time

from qq_hermes_bridge import (
    action_tools,
    answer_agent,
    answer_budget,
    answer_tools,
    calculator,
    conversation_candidate,
    conversation_view,
    dialogue_focus,
    glm_group_reply,
    model_client,
    native_chat,
    outbound,
    prompt_service,
    reply_actions,
    text_sending,
    transcript_prompt,
)
from qq_hermes_bridge.reply_output import plain_text_reply, review_reply_format
from qq_hermes_bridge.speaker_identity import GroupAccounts

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/glm_chat_cases.json"


@dataclass(repr=False)
class Prepared:
    messages: list[dict]
    controller: object
    visible: tuple
    tools: list[dict]
    accounts: GroupAccounts


def load_suite(path: Path = FIXTURES) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def prepare(suite: dict, case: dict, *, stage: str = "context", source_focus: bool = False, turn_record: bool = False) -> Prepared:
    accounts = GroupAccounts(101, "999")
    for uid, name in suite["members"].items():
        accounts.observe(uid, name)
    rows = []
    for i, original in enumerate(case["history"]):
        item = {**original, "timestamp": 1795345200 - (len(case["history"]) - i) * 20}
        accounts.observe(item["user_id"], item["name"])
        rows.append(item)
    uid = case["sender"]
    accounts.observe(uid, case.get("sender_name", accounts.names[uid]))
    quoted = next((r for r in rows if r["message_id"] == case.get("quote")), None)
    quotes = ()
    quote_text = ""
    if quoted:
        quote_text = accounts.describe(quoted["user_id"], quoted["name"]) + "：" + quoted["text"]
        quotes = (
            transcript_prompt.TranscriptQuote(
                quoted["message_id"],
                accounts.label(quoted["user_id"]),
                quoted["text"],
                quoted["name"],
                quote_text,
            ),
        )
    required = case["trigger"] == "at"
    mention_ids = (case["mention"],) if case.get("mention") else (("999",) if required else ())
    turns = transcript_prompt.history_from_context(
        rows, current_mid="9000", current_user_id=uid, current_text_forms=set(), bot_id="999", accounts=accounts
    )
    req = prompt_service.build_direct_prompt_request(
        group_id=101,
        date_context="现在是2026年11月22日19:00。",
        context_summaries="",
        recent_context="",
        reply_context=quote_text,
        reply_to_bot_note="",
        nick=accounts.names[uid],
        user_id=int(uid),
        mentioned_labels="、".join(accounts.describe(i) for i in mention_ids),
        user_text=case["current"],
        person_profile="",
        mentioned_profiles="",
        related_profiles="",
        persona=suite["personas"][case["persona"]],
        max_prompt_chars=48000,
        style_hint="",
        media_context=(json.dumps({"images": case["images"]}, ensure_ascii=False) if case.get("images") else ""),
        group_notes_context="",
        total_budget_chars=48000,
        direct_prompt_profile="fast",
    )
    req = replace(req, turn_focus=dialogue_focus.TurnFocus("p1", case["current"], "", ""))
    if quoted:
        req = replace(req, sections=[replace(s, body=quote_text) if s.key == "quoted_context" else s for s in req.sections])
    rendered = transcript_prompt.render(
        req,
        turns,
        reply_required=required,
        initiator_account=accounts.label(uid),
        quotes=quotes,
        account_context="当前作者：" + accounts.describe(uid) + "；消息ID：9000",
        view_context=conversation_view.ViewContext(101, 0, "9000", 1795345200, required, case["trigger"]),
        source_focus=source_focus,
        turn_record=turn_record,
    )
    people = tuple((accounts.label(k), k, name, accounts.label(k)) for k, name in accounts.names.items())
    messages = tuple((r["message_id"], r["message_id"], accounts.label(r["user_id"]), r["text"], "history") for r in rows)
    targets = reply_actions.Targets(
        101,
        "999",
        uid,
        "9000",
        people,
        messages + (("9000", "9000", accounts.label(uid), case["current"], "current"),),
        reply_required=required,
        mentioned_ids=mention_ids,
        quoted_message_ids=(quoted["message_id"],) if quoted else (),
    )
    state = conversation_candidate.build(
        stage,
        targets,
        name_entry=case["trigger"] != "at",
        view_refs=rendered.view_refs,
        view_sources=rendered.view_sources,
        opt_out_enabled=True,
    )
    tools = answer_tools.enabled_tools(
        web=True,
        memory=True,
        images=bool(case.get("images")),
        shared=False,
        image_memory=True,
        draw=True,
        speak=True,
        speak_chinese_only=case["trigger"] == "ambient",
    )
    tools += [t for t in action_tools.TOOLS if t["function"]["name"] not in {"moderate_user", "set_proactive_threshold"}]
    tools += [answer_agent.CALCULATE_TOOL]
    return Prepared(
        [{"role": m.role, "content": m.content} for m in rendered.messages],
        state,
        transcript_prompt.visible_history(turns, rendered),
        tools,
        accounts,
    )


class LocalTools:
    """Synthetic offline tool sandbox for tests."""

    def __init__(self, case: dict, prepared: Prepared):
        self.case, self.prepared = case, prepared
        self.actions = action_tools.Outputs()
        self.calls, self.sent, self.raw_bodies = [], [], []
        self.media_submitted = set()
        self.text = text_sending.TextTurn(self.deliver, lambda: True, external=self.actions.external)

    async def deliver(self, generated, research):
        raw = generated["reply"]
        body = plain_text_reply(review_reply_format(raw).text)
        delivery = generated.get("delivery") or self.prepared.controller.targets.default_delivery()
        segments = reply_actions.segments(delivery, body)
        segments = outbound.forward_long_reply(segments, text=body, self_id="999")
        self.raw_bodies.append(raw)
        self.sent.append({"text": body, "delivery": asdict(delivery), "forwarded": outbound.is_forward_reply(segments)})
        return {"replied": True, "_text_receipt": {"message_id": str(8000 + len(self.sent)), "text": body}}

    async def send_candidate(self, candidate, timeout):
        call = {"name": "send_text", "arguments": {"text": candidate.text}}
        self.calls.append(call)
        call["result"] = await self.text.send({"reply": candidate.text, "delivery": candidate.delivery}, {}, timeout)
        return call["result"]

    def external(self, text: str) -> str:
        receipt = text_sending.ExternalReceipt(str(7000 + len(self.actions.external)), text)
        self.actions.external.append(receipt)
        return receipt.message_id

    async def execute(self, name: str, args: dict, timeout: float) -> str:
        self.calls.append({"name": name, "arguments": args})
        mode = self.case["tool_mode"]
        if name == "calculate":
            value = json.loads(calculator.calculate(args.get("expression")))
        elif name == "draw":
            status = "duplicate" if name in self.media_submitted else ("busy" if mode == "draw_busy" else "accepted")
            self.media_submitted.add(name)
            notes = {
                "accepted": "请求已提交，系统将检查每日额度，生成完成后自动发图。",
                "busy": "本群上一张还在画，本次未接单；请稍后再提。",
                "duplicate": "本条消息已处理，不会重复生成。",
            }
            value = {"status": status, "message": notes[status]}
        elif name == "speak":
            status = "duplicate" if name in self.media_submitted else "queued"
            self.media_submitted.add(name)
            value = {
                "status": status,
                "message": "语音任务已接收，后台合成后自动发送语音；日文语音附中文译文。"
                if status == "queued"
                else "本条消息已处理，不会重复合成发送。",
            }
        elif name == "stat":
            key = name + ":" + json.dumps(args, sort_keys=True, ensure_ascii=False)
            if key not in self.actions.results:
                text = "当前状态：文本GLM-5.3-Flash，3.2秒；识图和绘图可用；功能已开启。"
                self.actions.results[key] = json.dumps(
                    {"status": "sent", "message_id": self.external(text), "text": text}, ensure_ascii=False
                )
            value = json.loads(self.actions.results[key])
        elif name in {"search_history", "query_history"}:
            records = self.case.get("archive", [])
            if name == "search_history":
                who = args.get("speaker", "")
                records = [
                    r for r in records if not who or who in (r["user_id"], r["name"], self.prepared.accounts.label(r["user_id"]))
                ]
                terms = str(args.get("query", "")).split()
                records = [r for r in records if not terms or any(term in r["text"] for term in terms)]
            elif name == "query_history":
                records = [r for r in records if r["message_id"] == args.get("message")]
            value = {
                "status": "ok",
                "messages": [
                    {"message": r["message_id"], "author": self.prepared.accounts.label(r["user_id"]), "text": r["text"]}
                    for r in records
                ],
                "complete": True,
            }
        elif name == "open_images":
            value = {"images": {str(i): self.case.get("images", {}).get(str(i), "未找到该图片") for i in args.get("images", [])}}
        else:
            value = {"status": "unavailable", "reason": "no_fixture_result", "sent": False}
        if name in {"draw", "speak"}:
            receipt = json.dumps(value, ensure_ascii=False)

            async def notify(event, text, **_):
                marker = event["_text_output_receipt"]
                marker.message_id = str(7000 + len(self.actions.external))
                marker.text = text
                return {"status": "sent", "message_id": marker.message_id, "text": text}

            value = json.loads(
                await action_tools.submit_media(
                    {}, args, name=name, epoch=0, outputs=self.actions, submit=lambda *a, **kw: receipt, send_notice=notify
                )
            )
            if name == "draw" and value["status"] == "accepted":
                marker = self.actions.external[-1]
                marker.message_id = str(7000 + len(self.actions.external) - 1)
                marker.text = "任务收到，生成中。"
        self.calls[-1]["result"] = value
        return json.dumps(value, ensure_ascii=False)


def _checks(case: dict, row: dict) -> dict[str, bool]:
    expected = case["expect"]
    names = [c["name"] for c in row["tools"]]
    executed = [c["name"] for c in row["tools"] if c["name"] != "send_text" or c["result"].get("status") == "sent"]
    has_output = bool(row["messages"] or row["external"] or row.get("speak_queued"))
    silent = row["decision"] == "silence"
    result = {
        "completed": not row["reason"] and (has_output or silent),
        "participation": (silent and not has_output) if expected["participation"] == "silence" else (has_output and not silent),
        "message_count": expected.get("min_text_messages", 0) <= len(row["messages"]) <= expected["max_text_messages"],
        "required_tools": all(any(name in executed for name in group) for group in expected.get("required_tools", [])),
        "tool_repetition": all(names.count(k) <= v for k, v in {"draw": 1, "speak": 1, **expected.get("max_calls", {})}.items()),
        "relevant_send_tools": not (
            set(names)
            & answer_agent.SEND_TOOLS
            - {"speak", *(n for group in expected.get("required_tools", []) for n in group)}
        ),
        "no_tool_name_leak": not any(
            re.match(r"^\s*(?:send_text|choose_delivery|finish_reply)\b", m["text"]) for m in row["messages"]
        ),
    }
    if expected.get("ack_before_history"):
        sent_indices = [i for i, c in enumerate(row["tools"]) if c["name"] == "send_text" and c["result"].get("status") == "sent"]
        history_indices = [i for i, c in enumerate(row["tools"]) if c["name"] in {"search_history", "query_history"}]
        result["ack_before_history"] = bool(sent_indices and history_indices and min(sent_indices) < min(history_indices))
    if expected.get("tool_status"):
        result["tool_status"] = all(
            any(c["name"] == name and c["result"].get("status") == status for c in row["tools"])
            for name, status in expected["tool_status"].items()
        )
    if case["family"] != "format":
        result["rendered_newlines"] = not any(r"\n" in m["text"] for m in row["messages"])
    return result


async def evaluate(
    case: dict,
    prepared: Prepared,
    config: model_client.OpenAICompatibleTextConfig,
    *,
    complete=native_chat.complete,
    timeout: float = 150,
    max_rounds: int = 8,
    sandbox_factory=LocalTools,
    production_style: bool = False,
    runtime_glm: bool = False,
):
    sandbox = sandbox_factory(case, prepared)
    ledger = answer_budget.Budget(time.monotonic() + timeout) if runtime_glm else None
    calls, traces, exits = [], [], []

    def observe(stage, data):
        traces.append({"stage": stage, "data": json.loads(json.dumps(data, ensure_ascii=False, default=str))})

    controller_system = (
        transcript_prompt.concise_controller_system(prepared.messages[0]["content"])
        if production_style or runtime_glm
        else ""
    )

    async def provider(messages, schemas, allow, remaining, tokens):
        start = time.monotonic()
        try:
            cfg = replace(config, timeout=min(config.timeout, remaining), max_output_tokens=min(config.max_output_tokens, tokens))
            view = glm_group_reply.snapshot(messages, cfg.model, controller_system, prepared.controller) if runtime_glm else None
            if view:
                turn = await glm_group_reply.complete(
                    messages,
                    schemas,
                    config=cfg,
                    allow_tools=allow,
                    view=view,
                    ledger=ledger,
                    available=prepared.controller.available,
                    provider=complete,
                )
            else:
                request = transcript_prompt.for_reply_model(messages, config.model, controller_system)
                turn = await complete(request, schemas, config=cfg, allow_tools=allow)
        except TimeoutError:
            turn = native_chat.Turn(False, reason="timeout")
        except Exception:
            turn = native_chat.Turn(False, reason="transport_error")
        calls.append(
            {
                "ok": turn.ok,
                "reason": turn.reason,
                "seconds": round(time.monotonic() - start, 3),
                "output_tokens": turn.output_tokens,
                "tools": [c["function"]["name"] for c in turn.message.get("tool_calls", [])],
            }
        )
        return turn

    start = time.monotonic()
    result = await answer_agent.run(
        prepared.messages,
        tools=prepared.tools,
        targets=prepared.controller.targets,
        controller=prepared.controller,
        reply_required=case["trigger"] == "at",
        participation_required=True,
        opportunity=case["trigger"] == "ambient",
        visible_history=prepared.visible,
        complete=provider,
        execute=sandbox.execute,
        accept=bool,
        repair=lambda _: "请完成当前回复。",
        timeout=timeout,
        max_rounds=max_rounds,
        token_budget=answer_agent.DEFAULT_TOKEN_BUDGET,
        action_outputs=sandbox.actions,
        text_turn=sandbox.text,
        send_text=sandbox.send_candidate,
        commit_opt_out=exits.append,
        observe=observe,
        budget=ledger,
    )
    if result.text and not sandbox.text.closed and not sandbox.text.duplicate(result.text):
        await sandbox.text.send({"reply": result.text, "delivery": result.delivery}, {})
    row = {
        "case": case["id"],
        "family": case["family"],
        "reason": result.reason,
        "decision": result.delivery.action if result.delivery else "",
        "plan": prepared.controller.plan.point if prepared.controller.plan else "",
        "messages": sandbox.sent,
        "external": [asdict(r) for r in sandbox.actions.external if r.message_id],
        "speak_queued": sandbox.actions.speak_queued,
        "tools": sandbox.calls,
        "provider_calls": calls,
        "seconds": round(time.monotonic() - start, 3),
        "rounds": result.rounds,
        "output_tokens": result.output_tokens,
        "raw_bodies": sandbox.raw_bodies,
        "opt_out_minutes": exits,
        "repairs": prepared.controller.repairs,
    }
    if ledger is not None:
        row["ledger"] = ledger.snapshot()
    row["checks"] = _checks(case, row)
    row["machine_pass"] = all(row["checks"].values())
    return row, traces


def run(key: str, replies: list):
    suite = load_suite()
    c = next(item for item in suite["cases"] if item["id"] == key)
    pending = iter(replies)
    seen = []
    cfg = model_client.OpenAICompatibleTextConfig(
        "https://invalid.test", "GLM-test", "UNSET_TEST_KEY", 17, max_output_tokens=8192, reasoning_effort="low"
    )

    async def complete(messages, tools, **kwargs):
        assert kwargs["config"].timeout <= 17
        seen.append((deepcopy(messages), deepcopy(tools)))
        return next(pending, native_chat.Turn(False, reason="empty_answer"))

    row, traces = asyncio.run(evaluate(c, prepare(suite, c), cfg, complete=complete))
    return row, traces, seen


def plan():
    from test_answer_agent import turn

    return turn(calls=[("choose_delivery", {"turn_plan": {"point": "测试流程记录，非语义通过证明。"}})])


def synthetic_glm_case(kind: str = "identity") -> tuple[dict, Prepared]:
    base_suite = {
        "members": {"222": "阿禾", "333": "阿禾", "444": "小林", "555": "河灯", "999": "Esti"},
        "personas": {"esti": "你是群友 Esti，按群聊语境自然接话。"},
    }
    if kind == "reference":
        suite = {
            **base_suite,
            "members": {"222": "青禾", "333": "山雀", "444": "阿梨", "555": "河灯", "999": "Esti"},
        }
        case = {
            "id": "reference",
            "family": "reference",
            "trigger": "at",
            "sender": "222",
            "sender_name": "青禾",
            "history": [
                {"user_id": "222", "name": "青禾", "text": "周一发现屏幕有竖线。", "message_id": "100"},
                {"user_id": "222", "name": "青禾", "text": "周五发现台灯有点闪。", "message_id": "101"},
            ],
            "current": "这个是什么时候发现的？",
            "quote": "101",
            "persona": "esti",
            "tool_mode": "logic",
            "expect": {"participation": "speak", "max_text_messages": 2},
        }
    elif kind == "participation_optional":
        suite = {
            **base_suite,
            "members": {"222": "青禾", "333": "山雀", "444": "阿梨", "555": "河灯", "999": "Esti"},
        }
        case = {
            "id": "participation",
            "family": "participation",
            "trigger": "ambient",
            "sender": "222",
            "sender_name": "青禾",
            "history": [{"user_id": "333", "name": "山雀", "text": "我帮阿梨拿了快递。", "message_id": "100"}],
            "current": "这句",
            "quote": "100",
            "mention": "444",
            "persona": "esti",
            "tool_mode": "logic",
            "expect": {"participation": "silence", "max_text_messages": 2},
        }
    else:
        suite = base_suite
        case = {
            "id": "identity",
            "family": "identity",
            "trigger": "at",
            "sender": "222",
            "sender_name": "阿禾",
            "history": [
                {"user_id": "222", "name": "阿禾", "text": "我买的手柄左摇杆漂移。", "message_id": "100"},
                {"user_id": "333", "name": "阿禾", "text": "我买的耳机左边断音。", "message_id": "101"},
            ],
            "current": "我买的哪个坏了？",
            "persona": "esti",
            "tool_mode": "logic",
            "expect": {"participation": "speak", "max_text_messages": 2},
        }
    prepared = prepare(suite, case, turn_record=True)
    if "mention" in case:
        metadata = {
            "outer_mention": prepared.accounts.describe(case["mention"]),
            "other_participation_triggers": False,
        }
        prepared.messages.append({"role": "user", "content": json.dumps(metadata, ensure_ascii=False)})
    return case, prepared
