"""Deterministic JRRP (今日人品) command helpers.

File paths and logging callbacks are provided by callers so this module can be
reused by other chat bridges without depending on QQ/Hermes bridge globals.
"""
from __future__ import annotations

import hashlib
import json
import random
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from . import matching

DEFAULT_RESULTS: dict[str, Any] = {
    "levels": [
        {
            "name": "天选之人",
            "min": 100,
            "max": 100,
            "entries": [
                {
                    "face": "✧*｡٩(ˊᗜˋ*)و✧*｡",
                    "comment": "今日欧气爆棚，群友请排队沾光。",
                    "fortune": "上上签：万事开门红，想做的事今天大胆试。",
                    "yi": "许愿开局",
                    "ji": "浪费好运",
                },
                {
                    "face": "ヾ(≧▽≦*)o",
                    "comment": "随机数都站你这边，属于天命加身。",
                    "fortune": "上上签：机会主动靠近，顺手一接就是惊喜。",
                    "yi": "主动出击",
                    "ji": "犹豫不决",
                },
                {
                    "face": "ᕕ( ᐛ )ᕗ",
                    "comment": "今日人品拉满，建议截图镇群。",
                    "fortune": "上上签：顺风局已开，记得分点好运给大家。",
                    "yi": "冲刺目标",
                    "ji": "低估自己",
                },
            ],
        },
        {
            "name": "大吉",
            "min": 90,
            "max": 99,
            "entries": [
                {
                    "face": "٩(ˊᗜˋ*)و",
                    "comment": "好运在线，今天适合把进度往前推。",
                    "fortune": "上签：顺势行动，越拖越浪费今日顺风。",
                    "yi": "推进正事",
                    "ji": "拖延摸鱼",
                },
                {
                    "face": "ヽ(✿ﾟ▽ﾟ)ノ",
                    "comment": "状态很亮眼，认真出手容易有好结果。",
                    "fortune": "上签：好消息多半藏在第一次尝试后。",
                    "yi": "表达想法",
                    "ji": "临阵退缩",
                },
                {
                    "face": "╰(*°▽°*)╯",
                    "comment": "今日人品优秀，群友看了都想蹭蹭。",
                    "fortune": "上签：贵人运微亮，适合开口争取机会。",
                    "yi": "大胆争取",
                    "ji": "过度保守",
                },
            ],
        },
        {
            "name": "中吉",
            "min": 75,
            "max": 89,
            "entries": [
                {
                    "face": "(｡･ω･｡)ﾉ",
                    "comment": "稳中带喜，正常发挥就能赢一小局。",
                    "fortune": "中上签：稳扎稳打，别被小波动带偏。",
                    "yi": "按计划走",
                    "ji": "频繁改主意",
                },
                {
                    "face": "(￣▽￣)~*",
                    "comment": "运势偏上，适合把手头事做顺。",
                    "fortune": "中上签：整理节奏后，容易捡到小惊喜。",
                    "yi": "整理计划",
                    "ji": "三心二意",
                },
                {
                    "face": "(｡•̀ᴗ-)✧",
                    "comment": "好运不夸张，但足够支撑稳定发挥。",
                    "fortune": "中上签：事情会往可控方向走，保持节奏。",
                    "yi": "稳步推进",
                    "ji": "被情绪带跑",
                },
            ],
        },
        {
            "name": "小吉",
            "min": 60,
            "max": 74,
            "entries": [
                {
                    "face": "(・ω・)ノ",
                    "comment": "小吉护体，今天适合轻装上阵。",
                    "fortune": "小签：先做确定的事，再碰一点小运气。",
                    "yi": "见好就收",
                    "ji": "贪多求快",
                },
                {
                    "face": "(๑´ㅂ`๑)",
                    "comment": "运势温和上扬，慢慢来会更顺。",
                    "fortune": "小签：别急着求爆发，细水长流也有收获。",
                    "yi": "慢慢推进",
                    "ji": "急着翻盘",
                },
                {
                    "face": "(ง ˘ω˘ )ว",
                    "comment": "今天问题不大，适合做点轻松小突破。",
                    "fortune": "小签：小事有利，大事先观察风向。",
                    "yi": "处理小事",
                    "ji": "硬开大坑",
                },
            ],
        },
        {
            "name": "平",
            "min": 40,
            "max": 59,
            "entries": [
                {
                    "face": "(￣ω￣)",
                    "comment": "风平浪静，今天正常发挥即可。",
                    "fortune": "平签：把该做的做完，就是今日胜利。",
                    "yi": "收尾整理",
                    "ji": "盲目下注",
                },
                {
                    "face": "(・_・)",
                    "comment": "运势平稳，没有增益，也没有大坑。",
                    "fortune": "平签：不必强求爆发，按自己的节奏来。",
                    "yi": "稳住节奏",
                    "ji": "强行加速",
                },
                {
                    "face": "(。・・)ノ",
                    "comment": "平平淡淡才是真，今天主打一个稳。",
                    "fortune": "平签：适合修补旧事，不适合赌新奇迹。",
                    "yi": "查漏补缺",
                    "ji": "冲动决定",
                },
            ],
        },
        {
            "name": "小凶",
            "min": 20,
            "max": 39,
            "entries": [
                {
                    "face": "_(:з」∠)_",
                    "comment": "略有波折，谨慎一点问题不大。",
                    "fortune": "下签：多检查少冒险，能避的坑别踩。",
                    "yi": "反复确认",
                    "ji": "硬着头冲",
                },
                {
                    "face": "(；′⌒`)",
                    "comment": "今天可能有点卡手，建议先稳住。",
                    "fortune": "下签：退半步不丢人，省下力气更划算。",
                    "yi": "保守处理",
                    "ji": "和概率较劲",
                },
                {
                    "face": "(つ﹏⊂)",
                    "comment": "小凶提醒：别急，慢一点反而少出错。",
                    "fortune": "下签：重要决定多等等，明天再看也不迟。",
                    "yi": "延后决策",
                    "ji": "上头加码",
                },
            ],
        },
        {
            "name": "凶",
            "min": 5,
            "max": 19,
            "entries": [
                {
                    "face": "(╯°□°）╯︵ ┻━┻",
                    "comment": "今日运势偏低，建议先别上头。",
                    "fortune": "凶签：低调避战，不和概率讲道理。",
                    "yi": "减少操作",
                    "ji": "激情开团",
                },
                {
                    "face": "(；д；)",
                    "comment": "今天适合保守行事，能不赌就不赌。",
                    "fortune": "凶签：少开新坑，多保已有成果。",
                    "yi": "守住成果",
                    "ji": "冒险尝试",
                },
                {
                    "face": "_(:3」∠)_",
                    "comment": "建议低调一点，把损失控制住就是赢。",
                    "fortune": "凶签：今日不宜硬刚，明天再战更稳。",
                    "yi": "及时止损",
                    "ji": "死磕到底",
                },
            ],
        },
        {
            "name": "大凶",
            "min": 0,
            "max": 4,
            "entries": [
                {
                    "face": "Σ(っ °Д °;)っ",
                    "comment": "今日运势触底，建议立刻进入防御姿态。",
                    "fortune": "大凶签：诸事先缓，主打平安落地。",
                    "yi": "原地苟住",
                    "ji": "高风险操作",
                },
                {
                    "face": "(╥﹏╥)",
                    "comment": "随机数下手有点重，今天先别硬碰硬。",
                    "fortune": "大凶签：别加码，先把自己藏进安全区。",
                    "yi": "低调潜行",
                    "ji": "逆风硬冲",
                },
                {
                    "face": "_(:з」∠)_",
                    "comment": "今日适合静音模式，等运气回暖再说。",
                    "fortune": "大凶签：暂停高风险事项，安全第一。",
                    "yi": "等待回暖",
                    "ji": "赌命翻盘",
                },
            ],
        },
    ]
}
JRRP_SCORE_COMPONENTS: tuple[tuple[float, float, float], ...] = (
    (0.70, 75.0, 8.0),
    (0.20, 65.0, 18.0),
    (0.10, 45.0, 22.0),
)
JRRP_SCORE_TOTAL_WEIGHT = sum(weight for weight, _, _ in JRRP_SCORE_COMPONENTS)
JRRP_SCORE_RETRY_LIMIT = 64
DEFAULT_LEVEL = DEFAULT_RESULTS["levels"][4]


def is_jrrp_command(text: str) -> bool:
    """Trigger only when the whole normalized message equals jrrp."""
    return matching.exact_normalized_match(text, "jrrp") | matching.exact_normalized_match(text, "jrro")


def load_json_dict(path: Path, *, on_error: Callable[[Exception], None] | None = None) -> dict[str, Any]:
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
    except Exception as exc:
        if on_error is not None:
            on_error(exc)
    return {}


def save_json_dict(path: Path, state: dict[str, Any], *, on_error: Callable[[Exception], None] | None = None) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as exc:
        if on_error is not None:
            on_error(exc)


def pick_option(options: Any, seed: str, salt: str) -> str:
    if not isinstance(options, list) or not options:
        return ""
    idx = int(hashlib.sha256(f"{seed}:{salt}".encode("utf-8")).hexdigest()[:8], 16) % len(options)
    return str(options[idx])


def pick_entry(options: Any, seed: str, salt: str) -> dict[str, Any]:
    if not isinstance(options, list) or not options:
        return {}
    entries = [entry for entry in options if isinstance(entry, dict)]
    if not entries:
        return {}
    idx = int(hashlib.sha256(f"{seed}:{salt}".encode("utf-8")).hexdigest()[:8], 16) % len(entries)
    return entries[idx]


def _score_component(rng: random.Random) -> tuple[float, float]:
    marker = rng.random() * JRRP_SCORE_TOTAL_WEIGHT
    cumulative = 0.0
    for weight, mean, stdev in JRRP_SCORE_COMPONENTS:
        cumulative += weight
        if marker <= cumulative:
            return mean, stdev
    _, mean, stdev = JRRP_SCORE_COMPONENTS[-1]
    return mean, stdev


def score_for_seed(seed: str) -> int:
    rng = random.Random(f"{seed}:score")
    for _ in range(JRRP_SCORE_RETRY_LIMIT):
        mean, stdev = _score_component(rng)
        sample = rng.gauss(mean, stdev)
        if 0 <= sample <= 100:
            return round(sample)
    return round(JRRP_SCORE_COMPONENTS[0][1])


def _matching_level(levels: Any, score: int) -> dict[str, Any] | None:
    if not isinstance(levels, list):
        return None
    for level in levels:
        if not isinstance(level, dict) or "min" not in level or "max" not in level or not level.get("name"):
            continue
        try:
            lo = int(level["min"])
            hi = int(level["max"])
        except Exception:
            continue
        if lo <= hi and lo <= score <= hi:
            return level
    return None


def level_for_score(results: dict[str, Any], score: int) -> dict[str, Any]:
    levels = results.get("levels") if isinstance(results, dict) else None
    return _matching_level(levels, score) or _matching_level(DEFAULT_RESULTS["levels"], score) or DEFAULT_LEVEL


def build_jrrp_reply(
    user_id: Any,
    nickname: str = "",
    now: datetime | None = None,
    *,
    load_state_fn: Callable[[], dict[str, Any]],
    save_state_fn: Callable[[dict[str, Any]], None],
    load_results_fn: Callable[[], dict[str, Any]],
) -> tuple[str, bool]:
    now = now or datetime.now()
    qq = str(user_id or "0")
    day = now.strftime("%Y%m%d")
    state_key = f"{day}:{qq}"
    state = load_state_fn()
    if state_key in state:
        return "你今日已经抽过了", False
    seed = now.strftime("%Y%m%d%H%M%S") + qq
    score = score_for_seed(seed)
    results = load_results_fn()
    level = level_for_score(results, score)
    level_name = str(level.get("name") or "平")
    entry = pick_entry(level.get("entries"), seed, "entry")
    face = str(entry.get("face") or "") if entry else pick_option(level.get("faces"), seed, "face")
    comment = str(entry.get("comment") or "") if entry else pick_option(level.get("comments"), seed, "comment")
    fortune = str(entry.get("fortune") or "") if entry else pick_option(level.get("fortunes"), seed, "fortune")
    yi = str(entry.get("yi") or "") if entry else pick_option(level.get("yis"), seed, "yi")
    ji = str(entry.get("ji") or "") if entry else pick_option(level.get("jis"), seed, "ji")
    mention = f"@{nickname} " if nickname else ""
    line2 = f"判定：{level_name}{(' ' + face) if face else ''}"
    lines = [f"{mention}今日人品：{score}/100", line2]
    if comment:
        lines.append(f"评语：{comment}")
    if fortune:
        lines.append(f"签文：{fortune}")
    if yi or ji:
        lines.append(f"宜：{yi or '—'}｜忌：{ji or '—'}")
    reply = "\n".join(lines)
    state[state_key] = {"seed": seed, "score": score, "level": level_name, "ts": now.isoformat()}
    save_state_fn(state)
    return reply, True
