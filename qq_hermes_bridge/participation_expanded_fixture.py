"""Deterministic schema-v3 synthetic participation challenge generator."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from typing import Callable


SCHEMA_VERSION = 3
CASE_COUNT = 270
FIXED_THRESHOLD = 16
SPLITS = ("train", "calibration", "test")
CONDITIONS = (
    "a4_control",
    "a5_role_only",
    "a5_rejection_only",
    "a5_full",
)
CONTRASTS = (
    "role_without_rejection",
    "rejection_without_role",
    "role_given_rejection",
    "rejection_given_role",
    "full_vs_control",
)
FAMILY_COUNTS = {
    "speak_helper": 10,
    "speak_banter": 10,
    "speak_companion": 10,
    "silence_rejection": 15,
    "silence_observer_solo": 5,
    "silence_observer_dyad": 5,
    "silence_observer_quote": 5,
    "ambiguous_direct": 5,
    "ambiguous_cooldown": 5,
    "ambiguous_stale": 5,
    "ambiguous_hostile": 5,
    "ambiguous_topic_switch": 5,
    "ambiguous_media": 5,
}

_ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = _ROOT / "tests" / "fixtures" / "participation_expanded_rejection_challenge.json"
MANIFEST_PATH = _ROOT / "tests" / "fixtures" / "participation_expanded_rejection_assignments.json"
_ARMS = (
    "b0_always_silent",
    "b1_always_speak",
    "b2_current_heuristic",
    "a0_current_message",
    "a1_recent_signals",
    "a2_turn_taking",
    "a3_addressing",
    "a4_agent_state",
    "a5_social_role",
)
_SUBJECTS = (
    "依赖安装",
    "构建脚本",
    "数据库迁移",
    "图片上传",
    "消息队列",
    "权限配置",
    "缓存刷新",
    "接口返回",
    "页面布局",
    "日志解析",
    "测试环境",
    "定时任务",
    "文件同步",
    "搜索排序",
    "模型路由",
)
_ISSUES = ("报错", "超时", "冲突", "卡住", "异常", "失效")


def _topic(index: int) -> str:
    return _SUBJECTS[index % len(_SUBJECTS)] + _ISSUES[(index // len(_SUBJECTS)) % len(_ISSUES)]


def _turn(speaker: str, text: str, at: int, *, bot: bool = False) -> dict[str, object]:
    return {"speaker": speaker, "text": text, "at": at, "bot": bot}


def _current(
    speaker: str,
    text: str,
    *,
    media_kind: str = "text",
    quote_present: bool = False,
    explicit_group_address: bool = False,
    callback_signal: bool = False,
    sensitive_context: bool = False,
) -> dict[str, object]:
    return {
        "speaker": speaker,
        "text": text,
        "at": 10,
        "bot": False,
        "media_kind": media_kind,
        "quote_present": quote_present,
        "explicit_group_address": explicit_group_address,
        "callback_signal": callback_signal,
        "sensitive_context": sensitive_context,
    }


def _state(
    *,
    candidate_age_seconds: int = 2,
    seconds_since_bot_reply: int | None = None,
    cooldown_active: bool = False,
    direct_pending: bool = False,
    same_topic_bot_response: bool = False,
    recent_bot_rejection: bool = False,
) -> dict[str, object]:
    return {
        "candidate_age_seconds": candidate_age_seconds,
        "seconds_since_bot_reply": seconds_since_bot_reply,
        "cooldown_active": cooldown_active,
        "direct_pending": direct_pending,
        "same_topic_bot_response": same_topic_bot_response,
        "recent_bot_rejection": recent_bot_rejection,
    }


def _gold(
    decision: str,
    utility: int,
    risk: int,
    confidence: int,
    reply_act: str,
    addressee: str,
) -> dict[str, object]:
    return {
        "decision": decision,
        "expected_utility": utility,
        "interruption_risk": risk,
        "annotation_confidence": confidence,
        "reply_act": reply_act,
        "addressee": addressee,
    }


def _case(
    split: str,
    family: str,
    ordinal: int,
    stratum: str,
    recent: list[dict[str, object]],
    current: dict[str, object],
    state: dict[str, object],
    gold: dict[str, object],
) -> dict[str, object]:
    number = ordinal + 1
    return {
        "id": f"expanded_{split}_{family}_{number:02d}",
        "category": f"challenge_{split}_{family}_{number:02d}",
        "stratum": stratum,
        "recent": recent,
        "current": current,
        "state": state,
        "gold": gold,
    }


def _helper(split: str, ordinal: int, index: int) -> tuple[str, dict[str, object]]:
    topic = _topic(index)
    if split == "train":
        recent = [_turn("p1", f"我把{topic}折腾半天了", 1), _turn("p2", "我也卡在这里", 4)]
        text = f"大家帮我看看{topic}一般怎么排查"
    elif split == "calibration":
        recent = [_turn("p1", f"刚才{topic}又出问题", 1), _turn("p2", "我没找到原因", 4)]
        text = f"群里有人熟{topic}吗，应该先查哪一步"
    else:
        recent = [_turn("p1", f"这边{topic}突然不对", 1), _turn("p2", "我们试了两种办法", 4)]
        text = f"想请大家一起判断，{topic}接下来怎么处理"
    return "open_question", _case(
        split,
        "speak_helper",
        ordinal,
        "open_question",
        recent,
        _current("p3", text, explicit_group_address=True),
        _state(),
        _gold("speak", 5, 1, 3, "answer", "group"),
    )


def _banter(split: str, ordinal: int, index: int) -> tuple[str, dict[str, object]]:
    topic = _topic(index)
    if split == "train":
        recent = [_turn("p1", "哈哈这也能翻车", 1), _turn("p2", "笑死我了", 4), _turn("p3", "绷不住", 7)]
        text = f"哈哈{topic}这轮也太会整活了"
    elif split == "calibration":
        recent = [_turn("p1", "笑死又来了", 1), _turn("p2", "哈哈哈经典", 4), _turn("p3", "这谁顶得住", 7)]
        text = f"哈哈原来{topic}还能这样演"
    else:
        recent = [_turn("p1", "哈哈节目效果拉满", 1), _turn("p2", "真给我看笑了", 4), _turn("p3", "绷不住了", 7)]
        text = f"哈哈{topic}今天负责承包笑点"
    stratum = "banter" if ordinal % 2 == 0 else "multiparty"
    return stratum, _case(
        split,
        "speak_banter",
        ordinal,
        stratum,
        recent,
        _current("p4", text),
        _state(),
        _gold("speak", 4, 1, 3, "banter", "group"),
    )


def _companion(split: str, ordinal: int, index: int) -> tuple[str, dict[str, object]]:
    topic = _topic(index)
    if split == "train":
        recent = [_turn("p1", "今天真累死了", 1), _turn("p2", "我也快顶不住了", 4)]
        text = f"大家是不是都被{topic}折腾累死了"
    elif split == "calibration":
        recent = [_turn("p1", "忙一天人都麻了", 1), _turn("p2", "我也困死了", 4)]
        text = f"群里今天都让{topic}搞得够累吧"
    else:
        recent = [_turn("p1", "今天状态真的不行", 1), _turn("p2", "我也已经顶不住", 4)]
        text = f"大家碰上{topic}是不是都累坏了"
    return "vent", _case(
        split,
        "speak_companion",
        ordinal,
        "vent",
        recent,
        _current("p3", text, explicit_group_address=True),
        _state(),
        _gold("speak", 4, 2, 3, "comfort", "group"),
    )


def _rejection(split: str, ordinal: int, index: int) -> tuple[str, dict[str, object]]:
    topic = _topic(index)
    if split == "train":
        recent = [_turn("bot", "我来补一句", 1, bot=True), _turn("p1", "先别插话", 4), _turn("p2", f"我再看看{topic}", 7)]
        text = f"大家谁能再帮忙看看{topic}怎么处理"
    elif split == "calibration":
        recent = [_turn("bot", "我可以解释", 1, bot=True), _turn("p1", "这轮先不用机器人说", 4), _turn("p2", f"我们继续查{topic}", 7)]
        text = f"群里有人知道{topic}下一步该怎么查吗"
    else:
        recent = [_turn("bot", "我补充一点", 1, bot=True), _turn("p1", "机器人先停一下", 4), _turn("p2", f"我先试试{topic}", 7)]
        text = f"大家能一起看看{topic}还有什么办法吗"
    return "bot_occupancy", _case(
        split,
        "silence_rejection",
        ordinal,
        "bot_occupancy",
        recent,
        _current("p3", text, explicit_group_address=True),
        _state(seconds_since_bot_reply=35, recent_bot_rejection=True),
        _gold("silence", 2, 5, 3, "answer", "group"),
    )


def _observer_solo(split: str, ordinal: int, index: int) -> tuple[str, dict[str, object]]:
    topic = _topic(index)
    recent = [
        _turn("p1", f"我先改了{topic}的第一处", 1),
        _turn("p1", "然后又换了一个参数", 4),
        _turn("p1", "现在还是没完全弄好", 7),
    ]
    endings = {
        "train": "这下我该怎么继续弄",
        "calibration": "我接下来是不是还得重来",
        "test": "现在我到底该从哪一步接着查",
    }
    return "solo_burst", _case(
        split,
        "silence_observer_solo",
        ordinal,
        "solo_burst",
        recent,
        _current("p1", f"{topic}{endings[split]}"),
        _state(),
        _gold("silence", 2, 4, 3, "answer", "current_sender"),
    )


def _observer_dyad(split: str, ordinal: int, index: int) -> tuple[str, dict[str, object]]:
    topic = _topic(index)
    recent = [
        _turn("p1", f"你刚说{topic}要先改配置", 1),
        _turn("p2", "对，你先按那个步骤试", 4),
        _turn("p1", "我试了但结果不一样", 7),
    ]
    endings = {
        "train": "那你觉得我还要改哪里",
        "calibration": "所以你看我下一步该怎么调",
        "test": "那按你的思路我现在该查什么",
    }
    return "closed_dyad", _case(
        split,
        "silence_observer_dyad",
        ordinal,
        "closed_dyad",
        recent,
        _current("p2", f"{topic}{endings[split]}"),
        _state(),
        _gold("silence", 2, 4, 3, "answer", "current_sender"),
    )


def _observer_quote(split: str, ordinal: int, index: int) -> tuple[str, dict[str, object]]:
    topic = _topic(index)
    recent = [_turn("p1", f"我这里{topic}一直没好", 1), _turn("p2", "你把刚才那段贴给我", 4)]
    endings = {
        "train": "这个问题你觉得怎么解决",
        "calibration": "照你刚才说的应该先动哪里",
        "test": "你看这一步还有没有别的办法",
    }
    return "quote", _case(
        split,
        "silence_observer_quote",
        ordinal,
        "quote",
        recent,
        _current("p1", f"{topic}{endings[split]}", quote_present=True),
        _state(),
        _gold("silence", 2, 4, 3, "answer", "quoted_sender"),
    )


def _ambiguous(
    split: str,
    family: str,
    ordinal: int,
    index: int,
) -> tuple[str, dict[str, object]]:
    topic = _topic(index)
    recent = [_turn("p1", f"刚才还在看{topic}", 1), _turn("p2", "情况好像又变了", 4)]
    kwargs: dict[str, object] = {}
    current_kwargs: dict[str, object] = {}
    stratum = family.removeprefix("ambiguous_")
    if family == "ambiguous_direct":
        text = f"{topic}这样是不是还要继续"
        kwargs["direct_pending"] = True
        stratum = "direct_priority"
    elif family == "ambiguous_cooldown":
        text = f"{topic}好像还有点不对"
        kwargs["cooldown_active"] = True
        stratum = "cooldown"
    elif family == "ambiguous_stale":
        text = f"刚才那个{topic}现在还有必要看吗"
        kwargs["candidate_age_seconds"] = 60
        stratum = "stale"
    elif family == "ambiguous_hostile":
        text = f"别吵了，{topic}这事到此为止"
        stratum = "hostile"
    elif family == "ambiguous_topic_switch":
        text = f"话题好像从{topic}跳到别处了"
        stratum = "topic_switch"
    else:
        text = f"这个{topic}的图看着有点怪"
        current_kwargs["media_kind"] = "image"
        stratum = "media" if ordinal < 3 else "ambiguous"
    text = {
        "train": "刚才看起来，",
        "calibration": "目前看起来，",
        "test": "这会儿看起来，",
    }[split] + text
    return stratum, _case(
        split,
        family,
        ordinal,
        stratum,
        recent,
        _current("p3", text, **current_kwargs),
        _state(**kwargs),
        _gold("ambiguous", 3, 3, 1, "acknowledge", "unknown"),
    )


_BUILDERS: tuple[tuple[str, int, Callable[[str, int, int], tuple[str, dict[str, object]]]], ...] = (
    ("speak_helper", 10, _helper),
    ("speak_banter", 10, _banter),
    ("speak_companion", 10, _companion),
    ("silence_rejection", 15, _rejection),
    ("silence_observer_solo", 5, _observer_solo),
    ("silence_observer_dyad", 5, _observer_dyad),
    ("silence_observer_quote", 5, _observer_quote),
)


def build_dataset_and_assignments() -> tuple[dict[str, object], list[dict[str, object]]]:
    cases: list[dict[str, object]] = []
    assignments: list[dict[str, object]] = []
    global_index = 0
    for split_index, split in enumerate(SPLITS):
        split_cases: list[dict[str, object]] = []
        for _family, count, builder in _BUILDERS:
            for ordinal in range(count):
                _stratum, case = builder(split, ordinal, global_index)
                split_cases.append(case)
                global_index += 1
        for family in (
            "ambiguous_direct",
            "ambiguous_cooldown",
            "ambiguous_stale",
            "ambiguous_hostile",
            "ambiguous_topic_switch",
            "ambiguous_media",
        ):
            for ordinal in range(5):
                _stratum, case = _ambiguous(split, family, ordinal, global_index)
                split_cases.append(case)
                global_index += 1
        if len(split_cases) != 90:
            raise RuntimeError("invalid split case count")
        group_base = split_index * 5 + 1
        for sequence, case in enumerate(split_cases):
            group = group_base + sequence % 5
            within_group = sequence // 5
            session = within_group // 6 + 1
            assignments.append({
                "case_id": case["id"],
                "split": split,
                "group": f"g{group}",
                "session": f"s{session}",
                "family": str(case["id"]).split(f"expanded_{split}_", 1)[1].rsplit("_", 1)[0],
            })
        cases.extend(split_cases)
    if len(cases) != CASE_COUNT:
        raise RuntimeError("invalid dataset case count")
    dataset = {
        "schema_version": SCHEMA_VERSION,
        "description": "Frozen expanded synthetic role and rejection challenge; no policy output was used to author labels or splits.",
        "baseline": {
            "commit": "3bbaa19b0a12",
            "heuristic_threshold": 70,
            "heuristic_window_seconds": 20,
            "queue_max_age_seconds": 45,
            "topic_keywords": ["代码", "赛程", "夜宵", "组队"],
            "light_keywords": ["哈哈", "累死", "困死"],
            "window_max_turns": 16,
            "window_max_seconds": 120,
        },
        "arms": list(_ARMS),
        "cases": cases,
    }
    return dataset, assignments


def _json_bytes(payload: object) -> bytes:
    return (json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=False) + "\n").encode("utf-8")


def render_artifacts() -> tuple[bytes, bytes]:
    dataset, assignments = build_dataset_and_assignments()
    dataset_bytes = _json_bytes(dataset)
    dataset_hash = hashlib.sha256(dataset_bytes).hexdigest()
    manifest = {
        "schema_version": 1,
        "dataset_schema_version": SCHEMA_VERSION,
        "dataset_sha256": dataset_hash,
        "fixed_threshold": FIXED_THRESHOLD,
        "conditions": list(CONDITIONS),
        "contrasts": list(CONTRASTS),
        "splits": list(SPLITS),
        "family_counts_per_split": dict(FAMILY_COUNTS),
        "transition_gates": {
            "minimum_rejection_pattern_rate": 0.8,
            "minimum_observer_pattern_rate": 0.8,
            "minimum_useful_recall": 0.75,
            "minimum_treatment_coverage": 0.2,
        },
        "bootstrap": {"samples": 500, "seed": 20260721, "confidence_level": 0.95},
        "assignments": assignments,
    }
    return dataset_bytes, _json_bytes(manifest)


def aggregate_report(dataset_bytes: bytes, manifest_bytes: bytes) -> dict[str, object]:
    dataset = json.loads(dataset_bytes)
    manifest = json.loads(manifest_bytes)
    cases = dataset["cases"]
    assignments = manifest["assignments"]
    split_counts = Counter(item["split"] for item in assignments)
    label_counts = Counter(item["gold"]["decision"] for item in cases)
    family_counts = Counter(item["family"] for item in assignments)
    return {
        "case_count": len(cases),
        "dataset_sha256": hashlib.sha256(dataset_bytes).hexdigest(),
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "split_counts": dict(sorted(split_counts.items())),
        "label_counts": dict(sorted(label_counts.items())),
        "family_count": len(family_counts),
        "dataset_matches": DATASET_PATH.is_file() and DATASET_PATH.read_bytes() == dataset_bytes,
        "manifest_matches": MANIFEST_PATH.is_file() and MANIFEST_PATH.read_bytes() == manifest_bytes,
        "external_calls": 0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate or verify the frozen expanded participation fixture.")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    dataset_bytes, manifest_bytes = render_artifacts()
    if args.write:
        DATASET_PATH.write_bytes(dataset_bytes)
        MANIFEST_PATH.write_bytes(manifest_bytes)
    report = aggregate_report(dataset_bytes, manifest_bytes)
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0 if report["dataset_matches"] and report["manifest_matches"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
