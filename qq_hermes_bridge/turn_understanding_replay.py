"""Paired, no-send replay of the frozen invented group-understanding cases.

Only --live reads deployment model settings. Tools return fixture data, never
access archives, images, web services, or OneBot. Outputs need semantic review;
the answering model is never asked to grade itself.
"""
from __future__ import annotations

import argparse
import asyncio
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import time

from . import answer_agent, config_utils, model_client, model_routing, native_chat
from . import reply_actions, speaker_identity, transcript_prompt, turn_understanding

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/group_turn_understanding.json"
FIXTURE_SHA256 = "8ca751d621edf5c59152410d05944e6a01162b7893a5a9dcb04b99c40cf60be8"
ROLE = "你是这个虚构群里的聊天助手小岚。自然回应当前交流，不把谈到你当成向你发话。"
ACCOUNTS = {"甲": "111", "乙": "222", "丙": "333", "丁": "444", "小岚": "999"}


def build_case(case: dict):
    """Render identical original sources for both arms; never include expected."""
    accounts = speaker_identity.GroupAccounts(101, "999")
    for name, uid in ACCOUNTS.items():
        accounts.observe(uid, name)
    recent = []
    for i, text in enumerate(case["history"], 1):
        name = next((n for n in ACCOUNTS if text.startswith(n)), "甲")
        recent.append({"group_id": 101, "message_id": str(100 + i), "user_id": ACCOUNTS[name],
                       "name": name, "text": text, "timestamp": 1792728000 + i})
    text = case["current"].removeprefix("乙：")
    if case["actual_at"]:
        text = text.replace("@小岚", "").strip()
    segments = [{"type": "text", "data": {"text": text}}]
    if case["actual_at"]:
        segments.insert(0, {"type": "at", "data": {"qq": "999"}})
    quoted = next((r for r in recent if r["text"] == case.get("quote")), None)
    if quoted:
        segments.insert(0, {"type": "reply", "data": {"id": quoted["message_id"],
            "qq": quoted["user_id"], "text": quoted["text"]}})
    event = {"message_type": "group", "group_id": 101, "self_id": 999, "user_id": 222,
             "message_id": 200, "sender": {"nickname": "乙"}, "message": segments}
    targets = reply_actions.build(event, recent, accounts, current_text=text)
    history = "\n".join(f"#{i} " + json.dumps([r["message_id"], "2026-10-23T12:00:00+08:00",
        accounts.label(r["user_id"]), r["name"], r["user_id"] == "999", r["text"]], ensure_ascii=False)
        for i, r in enumerate(recent, 1))
    images = []
    for number in case.get("images", {}):
        source = next((r for r in recent if "图" + number in r["text"]), recent[0])
        images.append({"image": int(number), "message": source["message_id"],
                       "author": accounts.label(source["user_id"]), "status": "尚未读取"})
    current = {"message": "200", "author": accounts.label("222"), "name": "乙",
               "actual_mentions": [accounts.label("999")] if case["actual_at"] else [], "text": text}
    if quoted:
        current["quote"] = {"message": quoted["message_id"], "author": accounts.label(quoted["user_id"]), "text": quoted["text"]}
    messages = [{"role": "system", "content": transcript_prompt.SYSTEM + "\n" + ROLE},
                {"role": "user", "content": "近期原始群聊：\n" + history},
                {"role": "user", "content": "本轮图片目录：" + json.dumps(images, ensure_ascii=False)},
                {"role": "user", "content": "刚收到的消息：\n" + json.dumps(current, ensure_ascii=False)}]
    return messages, targets, accounts


async def replay(case: dict, enabled: bool, complete):
    messages, targets, accounts = build_case(case)
    understanding = turn_understanding.Understanding(targets, image_count=lambda: len(case.get("images", {}))) if enabled else None
    events = []

    async def execute(name, args, timeout):
        if name == "open_images":
            return "\n".join("图片" + str(i) + "：" + (case.get("images", {}).get(str(i)) or
                "本次读取失败，未取得图片内容，不能确认其中细节。") for i in args["images"])
        return "虚构夹具没有额外资料；全部可用原话已在当前输入中，本次查询未取得新结果。"

    def observe(stage, data):
        if stage == "model_round_result":
            msg = data.get("message") or {}
            events.append({"round": data["round"], "ok": data["ok"], "reason": data["reason"],
                           "duration_ms": data["duration_ms"], "content": msg.get("content", ""),
                           "tool_calls": msg.get("tool_calls", []), "usage": data.get("diagnostics", {})})
        elif stage in {"tool_result", "understanding_invalid", "completion_invalid"}:
            events.append({"stage": stage, **{k: data[k] for k in
                ("round", "tool", "observation", "reason", "error_type") if k in data}})

    start = time.monotonic()
    answer = await answer_agent.run(messages, tools=answer_agent.TOOLS, complete=complete, execute=execute,
        accept=lambda text: bool(text.strip()), repair=lambda _: "根据已有资料写可发送的正文。",
        targets=targets, participation_required=True, understanding=understanding,
        max_rounds=8, timeout=150, token_budget=24576, observe=observe)
    action = answer.delivery.action if answer.delivery else "failed"
    return {"id": case["id"], "arm": "understanding" if enabled else "control",
            "duration_ms": round((time.monotonic() - start) * 1000), "answer": asdict(answer),
            "action": action, "expected_action": case["expected"]["action"],
            "action_matches": action == case["expected"]["action"],
            "proposal": understanding.proposal if understanding else None,
            "accounts": {name: accounts.label(uid) for name, uid in ACCOUNTS.items()}, "events": events}


def private_json(path: Path, value):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)


async def live(output: Path, route: str = "primary"):
    raw = FIXTURE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != FIXTURE_SHA256:
        raise ValueError("fixture_changed")
    cases = json.loads(raw)["cases"]
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    # Normal configuration loading, in memory only. No private runtime import,
    # process-environment snapshot, credentials file or production persistence.
    config_utils.load_dotenv(ROOT / ".env")
    routing = model_routing.load_model_routing_config()
    override = bool(routing.direct_base_url)
    model = routing.direct_fast_model_alias or routing.primary_model
    base_url = routing.direct_base_url if override else routing.primary_base_url
    key_env = routing.direct_api_key_env if override else routing.primary_api_key_env
    if route == "fallback":
        if not routing.fallback_enabled or not native_chat.is_official_deepseek_endpoint(routing.fallback_base_url):
            raise ValueError("fallback_not_available")
        model, base_url, key_env = routing.fallback_model, routing.fallback_base_url, routing.fallback_api_key_env
    if not base_url or not os.getenv(key_env, ""):
        raise ValueError("model_config_missing")
    calls = output_tokens = transport_failures = 0
    started = time.monotonic()
    semaphore = asyncio.Semaphore(2)

    async def complete(messages, tools, allow, remaining, tokens_left):
        nonlocal calls, output_tokens, transport_failures
        if calls >= 192 or output_tokens >= 300000 or transport_failures >= 6 or time.monotonic() - started > 1200:
            return native_chat.Turn(False, reason="replay_budget")
        calls += 1
        result = await native_chat.complete(messages, tools, allow_tools=allow,
            config=model_client.OpenAICompatibleTextConfig(base_url, model, key_env,
                timeout=min(remaining, routing.direct_timeout_seconds or 30),
                max_output_tokens=min(routing.direct_max_output_tokens, tokens_left),
                reasoning_effort=routing.direct_reasoning_effort, usage_purpose="other"))
        output_tokens += result.output_tokens
        if result.reason in {"http_status", "timeout", "network_error", "transport_error", "http_config_missing"}:
            transport_failures += 1
        return result

    async def pair(index, case):
        async with semaphore:
            # Counterbalance order; no reruns or best-of-N selection.
            for enabled in ([False, True] if index % 2 == 0 else [True, False]):
                result = await replay(case, enabled, complete)
                private_json(output / (case["id"] + "." + result["arm"] + ".json"), result)
                print(json.dumps({k: result[k] for k in ("id", "arm", "action", "action_matches", "duration_ms")}), flush=True)

    private_json(output / "manifest.json", {"fixture_sha256": FIXTURE_SHA256, "model": model, "route": route,
        "role": "fixed invented assistant", "arms": 2, "cases": len(cases), "max_rounds": 8,
        "per_answer_seconds": 150, "token_budget": 24576, "max_requests": 192,
        "max_total_output_tokens": 300000, "max_seconds": 1200, "fallback": False,
        "max_transport_failures": 6, "external_image_search_or_qq_tools": False, "semantic_review": "pending"})
    await asyncio.gather(*(pair(i, case) for i, case in enumerate(cases)))
    private_json(output / "usage.json", {"model_requests": calls, "output_tokens": output_tokens,
        "duration_seconds": round(time.monotonic() - started, 3)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--route", choices=["primary", "fallback"], default="primary")
    args = parser.parse_args()
    asyncio.run(live(args.output_dir, args.route))


if __name__ == "__main__":
    main()
