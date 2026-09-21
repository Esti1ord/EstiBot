"""One-shot invented-image route comparison; never imports the bot runtime."""
from __future__ import annotations

import argparse
import asyncio
import base64
from dataclasses import dataclass, field
from io import BytesIO
import json
import os
from pathlib import Path
import statistics
import time

from PIL import Image, ImageDraw, ImageFont

from qq_hermes_bridge import config_utils, model_routing, openai_compat


MODELS = ("deepseek-flash", "gpt-5.6-luna", "gpt-5.6-terra", "gpt-5.5")
REPEATS = 2
TIMEOUT = 30
OUTPUT_TOKENS = 512
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


@dataclass(frozen=True)
class Case:
    name: str
    png: bytes = field(repr=False)
    question: str = field(repr=False)
    expected: dict = field(repr=False)


def fixtures() -> tuple[Case, ...]:
    cases = []

    def canvas(size):
        im = Image.new("RGB", size, "white")
        return im, ImageDraw.Draw(im)

    def text(draw, xy, value, size=28):
        draw.text(xy, value, fill="black", font=ImageFont.truetype(FONT, size, index=2))

    def case(name, im, question, expected):
        out = BytesIO()
        im.save(out, format="PNG")
        cases.append(Case(name, out.getvalue(), question, expected))

    im, d = canvas((900, 600))
    for i, line in enumerate(("纸鸢商店", "订单 QV-927", "日期 2026-09-21", "橙汁 3 × 7.50 = 22.50", "饼干 2 × 9.80 = 19.60", "实付 42.10", "备注 常温")):
        text(d, (45, 35 + i * 70), line)
    case("receipt", im, '读取订单号 code、日期 date、实付金额 total（两位小数的字符串）、备注 note。',
         {"code": "QV-927", "date": "2026-09-21", "total": "42.10", "note": "常温"})

    im, d = canvas((1200, 1500))
    text(d, (35, 20), "库存清单 / 行号  编号  库存  单价", 24)
    for n in range(1, 41):
        y = 80 + (n-1) * 32
        d.line((25, y+26, 1170, y+26), fill="#cccccc")
        for x, value in zip((35, 230, 520, 850), (f"R{n:02}", f"A{1000+n}", str(10+n), f"{n*137/100:.2f}")):
            text(d, (x, y), value, 18)
    text(d, (40, 1420), "校验 ZK-8046", 18)
    case("dense_table", im, '读取第 R07 行库存 stock、第 R23 行单价 price（两位小数字符串）、第 R37 行编号 code、底部校验码 check。',
         {"stock": 17, "price": "31.51", "code": "A1037", "check": "ZK-8046"})

    im, d = canvas((1000, 700))
    boxes = ((70, 80, 290, 220, "#ec7777", "A42"), (680, 80, 900, 220, "#77cf88", "B19"), (680, 460, 900, 600, "#7799ef", "C83"))
    for x1, y1, x2, y2, color, label in boxes:
        d.rectangle((x1, y1, x2, y2), fill=color, outline="black", width=3)
        text(d, (x1+65, y1+45), label, 36)
    d.line((300, 150, 650, 150), fill="black", width=6)
    d.polygon(((650, 150), (620, 135), (620, 165)), fill="black")
    d.line((790, 235, 790, 435), fill="black", width=6)
    d.polygon(((790, 435), (775, 405), (805, 405)), fill="black")
    case("diagram", im, '填蓝色方框文字 blue、直接指向蓝色方框的方框文字 parent、方框数 count、图中署名 author（没有则 null）。',
         {"blue": "C83", "parent": "B19", "count": 3, "author": None})

    im, d = canvas((800, 650))
    text(d, (250, 30), "周一早八", 48)
    d.ellipse((230, 130, 570, 470), fill="#ffe08b", outline="black", width=5)
    d.line((290, 260, 355, 270), fill="black", width=9)
    d.line((445, 270, 510, 260), fill="black", width=9)
    d.arc((345, 340, 455, 420), 190, 350, fill="black", width=6)
    text(d, (245, 520), "电量 1%", 48)
    case("cartoon", im, '读取上方文字 title、下方电量 percent（例如 50%）、人脸数量 faces、表情 mood（仅选：疲惫、高兴、愤怒、惊讶）。',
         {"title": "周一早八", "percent": "1%", "faces": 1, "mood": "疲惫"})
    return tuple(cases)


def score(text: str, expected: dict) -> tuple[int, bool]:
    value = text.strip()
    if value.startswith("```") and value.endswith("```"):
        value = value.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    try:
        result = json.loads(value)
    except (ValueError, TypeError):
        return 0, False
    if type(result) is not dict:
        return 0, False
    return sum(k in result and type(result[k]) is type(v) and result[k] == v for k, v in expected.items()), True


def credentials():
    config_utils.load_dotenv(Path(".env"))
    config = model_routing.load_model_routing_config()
    ref = config.primary_image_api_key_env
    relay_key = os.getenv(ref, "").strip() or (ref if ref.startswith("sk-") else "")
    ds_key = os.getenv("DEEPSEEK_APIKEY", "").strip()
    if not relay_key or not ds_key:
        raise ValueError("missing_credentials")
    relay = openai_compat.normalize_chat_completions_url(config.primary_image_base_url)
    return {model: ("https://api.deepseek.com/chat/completions", ds_key) if model == "deepseek-flash" else (relay, relay_key) for model in MODELS}


async def measure(model, case, route, repeat):
    body = {"model": model, "max_tokens": OUTPUT_TOKENS,
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": case.question + "只输出一个JSON对象，使用给定键名；看不清填null，不猜测，不解释。"},
                {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(case.png).decode(), "detail": "high"}},
            ]}]}
    if model == "deepseek-flash":
        body["thinking"] = {"type": "disabled"}
    record = {"model": model, "case": case.name, "repeat": repeat, "correct": 0, "total": len(case.expected), "status": "error"}
    start = time.perf_counter()
    try:
        response = await openai_compat.post_json_with_total_deadline(route[0], headers={"Authorization": "Bearer " + route[1]}, body=body, timeout=TIMEOUT)
        record["http_status"] = response.status_code
        if response.status_code != 200:
            record["status"] = "http_error"
        else:
            data = response.json()
            answer = openai_compat.extract_chat_text(data)
            record["correct"], valid = score(answer, case.expected)
            record["status"] = "ok" if valid else "invalid_output" if answer else "empty"
            finish = data.get("choices", [{}])[0].get("finish_reason")
            record["truncated"] = finish == "length"
            usage = data.get("usage", {})
            for key in ("prompt_tokens", "completion_tokens", "total_tokens", "prompt_cache_hit_tokens"):
                if type(usage.get(key)) is int:
                    record[key] = usage[key]
            details = usage.get("completion_tokens_details", {})
            if type(details) is dict and type(details.get("reasoning_tokens")) is int:
                record["reasoning_tokens"] = details["reasoning_tokens"]
    except (TimeoutError, asyncio.TimeoutError):
        record["status"] = "timeout"
    except Exception:
        record["status"] = "request_error"
    record["seconds"] = round(time.perf_counter() - start, 3)
    return record


async def run():
    routes = credentials()
    cases = fixtures()
    records = []
    disabled = set()
    for repeat in range(REPEATS):
        for index, case in enumerate(cases):
            shift = (index + repeat) % len(MODELS)
            for model in MODELS[shift:] + MODELS[:shift]:
                if model in disabled:
                    continue
                record = await measure(model, case, routes[model], repeat)
                records.append(record)
                print(json.dumps({"observation": record}), flush=True)
                if record.get("http_status") in {401, 403, 404}:
                    disabled.add(model)
    summary = {}
    for model in MODELS:
        rows = [r for r in records if r["model"] == model]
        times = [r["seconds"] for r in rows]
        summary[model] = {"calls": len(rows), "valid": sum(r["status"] == "ok" for r in rows),
                          "correct": sum(r["correct"] for r in rows), "total": sum(r["total"] for r in rows),
                          "median_seconds": round(statistics.median(times), 3), "max_seconds": max(times),
                          "input_tokens": sum(r.get("prompt_tokens", 0) for r in rows),
                          "output_tokens": sum(r.get("completion_tokens", 0) for r in rows)}
    print(json.dumps({"summary": summary}), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="explicitly authorize up to 32 paid requests")
    args = parser.parse_args()
    if not args.live:
        parser.error("--live is required")
    asyncio.run(run())
