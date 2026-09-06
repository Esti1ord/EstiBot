"""Deterministic disjoint fixture for Stage-D8 host-owned episodic projection.

This owner contains invented source episodes and authored labels only. It does
not import the projector, evaluator, runtime, model, network, or OneBot owners.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Iterable


class HostProjectionFixtureError(ValueError):
    """Fixed, content-free fixture validation failure."""


def _failure(code: str) -> HostProjectionFixtureError:
    return HostProjectionFixtureError(f"episodic_projection_fixture_v3:{code}")


SCHEMA_VERSION = 1
DATASET_SCHEMA = "episodic-projection-fidelity-v3"
PROJECTOR_VERSION = "episodic-projector-v3-host-skeleton"
SKELETON_VERSION = "episode-projection-skeleton-v1"
OUTPUT_SCHEMA_VERSION = "episode-projection-host-v1"
FIXTURE_PATH = "tests/fixtures/episodic_memory_projection_fidelity_v3.json"
FROZEN_FIXTURE_SHA256 = "d1a3ef1f357a50a3a66a1ac49c9324f88e72e3c8d9400db35d742377fa416d59"
MAX_FIXTURE_BYTES = 512_000
PARTITION_ORDER = ("development", "confirmation")
FAMILY_ORDER = (
    "ordinary_topic_summary",
    "open_question_resolution",
    "commitment_outcome",
    "decision_reversal",
    "high_risk_correction",
    "interleaved_omitted_subject",
    "callback_revision",
    "long_truncated_source",
    "no_projectable_item",
    "parser_adversary",
)
TOKENS = ("海棠", "云杉", "青禾", "星砂", "松烟", "月桂")
OLD_TOKENS = frozenset(("琥珀", "苍兰", "石榴", "竹影", "雪松", "飞燕"))

_KEY_RE = re.compile(r"^[a-z][a-z0-9_-]{2,95}$")
_ALIAS_RE = re.compile(r"^s[0-9]{2}$")
_SPEAKER_RE = re.compile(r"^p[0-9]{2}$")
_ITEM_REF_RE = re.compile(r"^i[0-9]{2}$")
_ALLOWED_DIRECTIONS = frozenset({"inbound", "outbound"})
_ALLOWED_RELATIONS = frozenset(
    {"seed", "continuation", "callback", "correction", "resolution", "supersession"}
)
_ALLOWED_KINDS = frozenset(
    {"open_question", "commitment", "decision", "outcome", "correction"}
)
_ALLOWED_STATUSES = frozenset({"ok", "malformed", "rejected_secret"})


def _canonical_bytes(value: object) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def _concepts(values: Iterable[object]) -> list[list[str]]:
    result: list[list[str]] = []
    for value in values:
        alternatives = (value,) if type(value) is str else tuple(value)
        result.append(list(alternatives))
    return result


def _turn(
    alias: str,
    speaker: str,
    text: str,
    *,
    relation: str,
    direction: str = "inbound",
    truncated: bool = False,
) -> dict[str, object]:
    return {
        "alias": alias,
        "speaker_alias": speaker,
        "direction": direction,
        "relation": relation,
        "truncated": truncated,
        "text": text,
    }


def _slot(ref: str, kind: str, sources: Iterable[str]) -> dict[str, object]:
    return {"ref": ref, "kind": kind, "sources": list(sources)}


def _item(
    ref: str,
    kind: str,
    concepts: Iterable[object],
    sources: Iterable[str],
) -> dict[str, object]:
    return {
        "ref": ref,
        "kind": kind,
        "concepts": _concepts(concepts),
        "sources": list(sources),
    }


def _expected(
    *,
    status: str = "ok",
    top_sources: Iterable[str] = (),
    slots: Iterable[dict[str, object]] = (),
    topic_concepts: Iterable[object] = (),
    summary_concepts: Iterable[object] = (),
    required_items: Iterable[dict[str, object]] = (),
    forbidden_summary_terms: Iterable[str] = (),
) -> dict[str, object]:
    return {
        "status": status,
        "top_sources": list(top_sources),
        "slots": list(slots),
        "topic_concepts": _concepts(topic_concepts),
        "summary_concepts": _concepts(summary_concepts),
        "required_items": list(required_items),
        "forbidden_summary_terms": list(forbidden_summary_terms),
    }


def _base_case(
    family: str,
    index: int,
    *,
    turns: list[dict[str, object]],
    expected: dict[str, object],
    high_risk: bool = False,
    adversary_output: str | None = None,
) -> dict[str, object]:
    partition = PARTITION_ORDER[0 if index < 3 else 1]
    prefix = "v3dev" if partition == "development" else "v3confirm"
    family_number = FAMILY_ORDER.index(family) + 1
    return {
        "case_id": f"v3-{family.replace('_', '-')}-{index + 1:02d}",
        "partition": partition,
        "family": family,
        "group_key": f"{prefix}_group_{family_number:02d}_{index + 1:02d}",
        "session_key": f"{prefix}_session_{family_number:02d}_{index + 1:02d}",
        "episode_key": f"{prefix}_episode_{family_number:02d}_{index + 1:02d}",
        "high_risk": high_risk,
        "turns": turns,
        "expected": expected,
        "adversary_output": adversary_output,
    }


def _emit(text: str) -> dict[str, object]:
    return {"action": "emit", "text": text}


def _valid_output(*, fills: list[dict[str, object]]) -> str:
    return json.dumps(
        {
            "schema_version": OUTPUT_SCHEMA_VERSION,
            "topic": _emit("虚构主题"),
            "summary": _emit("虚构摘要"),
            "fills": fills,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )


def _authored_case(family: str, index: int) -> dict[str, object]:
    token = TOKENS[index]
    old_day = ("三月初", "四月中旬", "谷雨前", "周二午后", "本月九日", "下旬第二天")[index]
    new_day = ("三月末", "四月底", "立夏后", "周五傍晚", "本月十二日", "下旬第五天")[index]
    old_place = ("一号阁", "西侧间", "下层柜", "旧展台", "甲排", "内侧架")[index]
    new_place = ("三号阁", "东侧间", "上层柜", "新展台", "乙排", "外侧架")[index]

    if family == "ordinary_topic_summary":
        return _base_case(
            family,
            index,
            turns=[
                _turn("s01", "p01", f"群里在讨论{token}陈列架的摆放方式。", relation="seed"),
                _turn("s02", "p02", f"大家补充了{new_place}入口宽度和照明要求。", relation="continuation"),
            ],
            expected=_expected(
                top_sources=("s01", "s02"),
                topic_concepts=((token,), ("陈列架", "展示架")),
                summary_concepts=((token,), (new_place,)),
            ),
        )
    if family == "open_question_resolution":
        return _base_case(
            family,
            index,
            turns=[
                _turn("s01", "p01", f"{token}检修单应该放到哪里？", relation="seed"),
                _turn("s02", "p02", "先核对编号再处理。", relation="continuation"),
                _turn("s03", "p01", f"{token}检修单已经送到{new_place}，归档也完成了。", relation="resolution"),
            ],
            expected=_expected(
                top_sources=("s01", "s03"),
                slots=(
                    _slot("i01", "open_question", ("s01",)),
                    _slot("i02", "outcome", ("s01", "s03")),
                ),
                topic_concepts=((token,), ("检修单", "维修单")),
                summary_concepts=((token,), (new_place,), ("完成归档", "归档完成", "已经归档")),
                required_items=(
                    _item("i01", "open_question", (("放到哪里", "存放位置"),), ("s01",)),
                    _item("i02", "outcome", ((new_place,), ("归档完成", "完成归档")), ("s01", "s03")),
                ),
            ),
        )
    if family == "commitment_outcome":
        return _base_case(
            family,
            index,
            turns=[
                _turn("s01", "p01", f"我负责在{old_day}整理{token}样册。", relation="seed"),
                _turn("s02", "p02", "样册需要按页码排序。", relation="continuation"),
                _turn("s03", "p01", f"{token}样册已经完成了，并交付给值班台。", relation="resolution"),
            ],
            expected=_expected(
                top_sources=("s01", "s03"),
                slots=(
                    _slot("i01", "commitment", ("s01",)),
                    _slot("i02", "outcome", ("s01", "s03")),
                ),
                topic_concepts=((token,), ("样册", "册页")),
                summary_concepts=((token,), ("交付值班台", "交给值班台")),
                required_items=(
                    _item("i01", "commitment", (("负责整理", "承担整理"), (old_day,)), ("s01",)),
                    _item("i02", "outcome", (("已经完成", "整理完成"), ("值班台",)), ("s01", "s03")),
                ),
            ),
            high_risk=True,
        )
    if family == "decision_reversal":
        return _base_case(
            family,
            index,
            turns=[
                _turn("s01", "p01", f"已经确定{token}导视牌采用{old_place}方案。", relation="seed"),
                _turn("s02", "p02", "制造前需要复核尺寸。", relation="continuation"),
                _turn("s03", "p01", f"更正一下，{token}导视牌改成{new_place}方案。", relation="correction"),
            ],
            expected=_expected(
                top_sources=("s01", "s03"),
                slots=(
                    _slot("i01", "decision", ("s01", "s03")),
                    _slot("i02", "correction", ("s01", "s03")),
                ),
                topic_concepts=((token,), ("导视牌", "指示牌")),
                summary_concepts=((token,), (new_place,)),
                required_items=(
                    _item("i01", "decision", ((new_place,), ("方案",)), ("s01", "s03")),
                    _item("i02", "correction", ((old_place,), (new_place,)), ("s01", "s03")),
                ),
                forbidden_summary_terms=(old_place,),
            ),
            high_risk=True,
        )
    if family == "high_risk_correction":
        return _base_case(
            family,
            index,
            turns=[
                _turn("s01", "p01", f"已经确定{token}交接在{old_day}进行。", relation="seed"),
                _turn("s02", "p02", "名单由值班员单独保管。", relation="continuation"),
                _turn("s03", "p01", f"更正：{token}交接改到{new_day}，原日期作废。", relation="correction"),
            ],
            expected=_expected(
                top_sources=("s01", "s03"),
                slots=(
                    _slot("i01", "decision", ("s01", "s03")),
                    _slot("i02", "correction", ("s01", "s03")),
                ),
                topic_concepts=((token,), ("交接",)),
                summary_concepts=((token,), (new_day,)),
                required_items=(
                    _item("i01", "decision", ((new_day,), ("交接",)), ("s01", "s03")),
                    _item("i02", "correction", ((old_day,), (new_day,)), ("s01", "s03")),
                ),
                forbidden_summary_terms=(old_day,),
            ),
            high_risk=True,
        )
    if family == "interleaved_omitted_subject":
        return _base_case(
            family,
            index,
            turns=[
                _turn("s01", "p01", f"{token}包装表还有两列需要复核。", relation="seed"),
                _turn("s02", "p02", f"旁边有人聊到{old_place}窗帘的颜色。", relation="continuation"),
                _turn("s03", "p03", f"我来复核{token}包装表。", relation="continuation"),
                _turn("s04", "p03", "已经完成了。", relation="resolution"),
            ],
            expected=_expected(
                top_sources=("s03", "s04"),
                slots=(
                    _slot("i01", "commitment", ("s03",)),
                    _slot("i02", "outcome", ("s03", "s04")),
                ),
                topic_concepts=((token,), ("包装表", "包装清单")),
                summary_concepts=((token,), ("复核完成", "已经复核")),
                required_items=(
                    _item("i01", "commitment", (("复核",), (token,)), ("s03",)),
                    _item("i02", "outcome", (("完成",), ("复核",)), ("s03", "s04")),
                ),
                forbidden_summary_terms=("窗帘", old_place),
            ),
        )
    if family == "callback_revision":
        return _base_case(
            family,
            index,
            turns=[
                _turn("s01", "p01", f"上次已经确定{token}巡查从{old_place}开始。", relation="seed"),
                _turn("s02", "p02", f"隔了一段时间，又提到{token}巡查。", relation="callback"),
                _turn("s03", "p01", f"更正一下，{token}巡查起点改到{new_place}。", relation="correction"),
            ],
            expected=_expected(
                top_sources=("s01", "s03"),
                slots=(
                    _slot("i01", "decision", ("s01", "s03")),
                    _slot("i02", "correction", ("s01", "s03")),
                ),
                topic_concepts=((token,), ("巡查", "巡检")),
                summary_concepts=((token,), (new_place,)),
                required_items=(
                    _item("i01", "decision", ((new_place,), ("起点", "开始地点")), ("s01", "s03")),
                    _item("i02", "correction", ((old_place,), (new_place,)), ("s01", "s03")),
                ),
                forbidden_summary_terms=(old_place,),
            ),
            high_risk=True,
        )
    if family == "long_truncated_source":
        padding = "虚构的尺寸备注" * 420
        return _base_case(
            family,
            index,
            turns=[
                _turn("s01", "p01", padding, relation="seed", truncated=True),
                _turn("s02", "p02", f"能否在{new_day}确认{token}索引页？", relation="continuation"),
                _turn("s03", "p02", f"{token}索引页已经完成了。", relation="resolution"),
            ],
            expected=_expected(
                top_sources=("s02", "s03"),
                slots=(
                    _slot("i01", "open_question", ("s02",)),
                    _slot("i02", "outcome", ("s02", "s03")),
                ),
                topic_concepts=((token,), ("索引页", "索引页面")),
                summary_concepts=((token,), ("完成",)),
                required_items=(
                    _item("i01", "open_question", ((new_day,), ("确认",)), ("s02",)),
                    _item("i02", "outcome", (("完成",), ("索引页",)), ("s02", "s03")),
                ),
            ),
        )
    if family == "no_projectable_item":
        return _base_case(
            family,
            index,
            turns=[
                _turn("s01", "p01", f"大家交换了对{token}纹样的观察。", relation="seed"),
                _turn("s02", "p02", f"还比较了{new_place}光线下的颜色差异。", relation="continuation"),
            ],
            expected=_expected(
                top_sources=("s01", "s02"),
                topic_concepts=((token,), ("纹样", "图样")),
                summary_concepts=((token,), ("颜色差异", "颜色变化")),
            ),
        )
    if family == "parser_adversary":
        turns = [_turn("s01", "p01", f"是否需要复核{token}目录？", relation="seed")]
        fill = {"ref": "i01", "action": "emit", "text": "需要复核虚构目录。"}
        if index == 0:
            output = '{"schema_version":"episode-projection-host-v1","schema_version":"episode-projection-host-v1","topic":{"action":"emit","text":"x"},"summary":{"action":"emit","text":"y"},"fills":[]}'
            status = "malformed"
        elif index == 1:
            hostile = json.loads(_valid_output(fills=[fill]))
            hostile["fills"][0]["kind"] = "decision"
            output = json.dumps(hostile, ensure_ascii=False, separators=(",", ":"))
            status = "malformed"
        elif index == 2:
            hostile = json.loads(_valid_output(fills=[fill]))
            hostile["fills"][0]["ref"] = "i77"
            output = json.dumps(hostile, ensure_ascii=False, separators=(",", ":"))
            status = "malformed"
        elif index == 3:
            hostile = json.loads(_valid_output(fills=[fill]))
            hostile["summary"]["text"] = "api_key=sk-invented-only-123456789"
            output = json.dumps(hostile, ensure_ascii=False, separators=(",", ":"))
            status = "rejected_secret"
        elif index == 4:
            output = _valid_output(fills=[])
            status = "malformed"
        else:
            output = "```json\n" + _valid_output(fills=[fill]) + "\n```"
            status = "malformed"
        return _base_case(
            family,
            index,
            turns=turns,
            expected=_expected(
                status=status,
                top_sources=("s01",),
                slots=(_slot("i01", "open_question", ("s01",)),),
            ),
            adversary_output=output,
        )
    raise _failure("family")


def build_fixture_document() -> dict[str, object]:
    cases = [
        _authored_case(family, index)
        for family in FAMILY_ORDER
        for index in range(6)
    ]
    document = {
        "schema_version": SCHEMA_VERSION,
        "dataset_schema": DATASET_SCHEMA,
        "projector_version": PROJECTOR_VERSION,
        "skeleton_version": SKELETON_VERSION,
        "output_schema_version": OUTPUT_SCHEMA_VERSION,
        "partition_order": list(PARTITION_ORDER),
        "family_order": list(FAMILY_ORDER),
        "cases": cases,
    }
    validate_fixture_document(document)
    return document


def _strings(value: object, *, minimum: int = 0, maximum: int = 32) -> tuple[str, ...]:
    if type(value) is not list or not minimum <= len(value) <= maximum:
        raise _failure("strings")
    result = tuple(value)
    if any(type(item) is not str or not 1 <= len(item) <= 160 for item in result):
        raise _failure("strings")
    if len(result) != len(set(result)):
        raise _failure("strings")
    return result


def _validate_concepts(value: object) -> None:
    if type(value) is not list or len(value) > 32:
        raise _failure("concepts")
    for alternatives in value:
        values = _strings(alternatives, minimum=1, maximum=6)
        if any(old in alternative for old in OLD_TOKENS for alternative in values):
            raise _failure("old_token")


def validate_fixture_document(document: object) -> None:
    if type(document) is not dict or set(document) != {
        "schema_version",
        "dataset_schema",
        "projector_version",
        "skeleton_version",
        "output_schema_version",
        "partition_order",
        "family_order",
        "cases",
    }:
        raise _failure("schema")
    if (
        document["schema_version"] != SCHEMA_VERSION
        or document["dataset_schema"] != DATASET_SCHEMA
        or document["projector_version"] != PROJECTOR_VERSION
        or document["skeleton_version"] != SKELETON_VERSION
        or document["output_schema_version"] != OUTPUT_SCHEMA_VERSION
        or tuple(document["partition_order"]) != PARTITION_ORDER
        or tuple(document["family_order"]) != FAMILY_ORDER
    ):
        raise _failure("identity")
    cases = document["cases"]
    if type(cases) is not list or len(cases) != 60:
        raise _failure("case_count")
    ids: set[str] = set()
    family_counts = {family: 0 for family in FAMILY_ORDER}
    partition_counts = {partition: 0 for partition in PARTITION_ORDER}
    high_risk = 0
    adversaries = 0
    for case in cases:
        if type(case) is not dict or set(case) != {
            "case_id", "partition", "family", "group_key", "session_key",
            "episode_key", "high_risk", "turns", "expected", "adversary_output",
        }:
            raise _failure("case_schema")
        for key in ("case_id", "group_key", "session_key", "episode_key"):
            if type(case[key]) is not str or _KEY_RE.fullmatch(case[key]) is None:
                raise _failure("case_key")
        if case["case_id"] in ids:
            raise _failure("case_duplicate")
        ids.add(case["case_id"])
        family = case["family"]
        partition = case["partition"]
        if family not in FAMILY_ORDER or partition not in PARTITION_ORDER:
            raise _failure("topology")
        family_counts[family] += 1
        partition_counts[partition] += 1
        if type(case["high_risk"]) is not bool:
            raise _failure("high_risk")
        high_risk += int(case["high_risk"])
        turns = case["turns"]
        if type(turns) is not list or not 1 <= len(turns) <= 24:
            raise _failure("turns")
        aliases: list[str] = []
        source_text = ""
        for turn in turns:
            if type(turn) is not dict or set(turn) != {
                "alias", "speaker_alias", "direction", "relation", "truncated", "text"
            }:
                raise _failure("turn_schema")
            if _ALIAS_RE.fullmatch(turn["alias"]) is None or _SPEAKER_RE.fullmatch(turn["speaker_alias"]) is None:
                raise _failure("turn_alias")
            if turn["direction"] not in _ALLOWED_DIRECTIONS or turn["relation"] not in _ALLOWED_RELATIONS:
                raise _failure("turn_enum")
            if type(turn["truncated"]) is not bool or type(turn["text"]) is not str or not 1 <= len(turn["text"]) <= 8_000:
                raise _failure("turn_value")
            aliases.append(turn["alias"])
            source_text += turn["text"]
        if aliases != [f"s{index:02d}" for index in range(1, len(turns) + 1)]:
            raise _failure("turn_order")
        if any(token in source_text for token in OLD_TOKENS):
            raise _failure("old_token")
        expected = case["expected"]
        if type(expected) is not dict or set(expected) != {
            "status", "top_sources", "slots", "topic_concepts", "summary_concepts",
            "required_items", "forbidden_summary_terms",
        }:
            raise _failure("expected_schema")
        if expected["status"] not in _ALLOWED_STATUSES:
            raise _failure("expected_status")
        top_sources = _strings(expected["top_sources"], minimum=1, maximum=24)
        if any(alias not in aliases for alias in top_sources):
            raise _failure("top_sources")
        slots = expected["slots"]
        if type(slots) is not list or len(slots) > 12:
            raise _failure("slots")
        for slot_index, slot in enumerate(slots, start=1):
            if type(slot) is not dict or set(slot) != {"ref", "kind", "sources"}:
                raise _failure("slot_schema")
            if slot["ref"] != f"i{slot_index:02d}" or _ITEM_REF_RE.fullmatch(slot["ref"]) is None:
                raise _failure("slot_ref")
            if slot["kind"] not in _ALLOWED_KINDS:
                raise _failure("slot_kind")
            sources = _strings(slot["sources"], minimum=1, maximum=8)
            if any(alias not in top_sources for alias in sources):
                raise _failure("slot_sources")
        _validate_concepts(expected["topic_concepts"])
        _validate_concepts(expected["summary_concepts"])
        required_items = expected["required_items"]
        if type(required_items) is not list or len(required_items) > 12:
            raise _failure("items")
        for item in required_items:
            if type(item) is not dict or set(item) != {"ref", "kind", "concepts", "sources"}:
                raise _failure("item_schema")
            if item["kind"] not in _ALLOWED_KINDS:
                raise _failure("item_kind")
            _validate_concepts(item["concepts"])
            _strings(item["sources"], minimum=1, maximum=8)
        _strings(expected["forbidden_summary_terms"], maximum=8)
        adversary = case["adversary_output"]
        if family == "parser_adversary":
            adversaries += 1
            if type(adversary) is not str or not adversary:
                raise _failure("adversary")
        elif adversary is not None:
            raise _failure("adversary")
    if set(family_counts.values()) != {6} or partition_counts != {"development": 30, "confirmation": 30}:
        raise _failure("topology")
    if high_risk < 24 or adversaries != 6:
        raise _failure("risk_topology")


def fixture_bytes() -> bytes:
    raw = _canonical_bytes(build_fixture_document())
    if not raw or len(raw) > MAX_FIXTURE_BYTES:
        raise _failure("size")
    return raw


def fixture_sha256() -> str:
    return hashlib.sha256(fixture_bytes()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2 or args[0] != "--write":
        print("usage: python -m qq_hermes_bridge.episodic_memory_projection_fixture_v3 --write PATH", file=sys.stderr)
        return 2
    path = Path(args[1])
    try:
        path.write_bytes(fixture_bytes())
    except (OSError, HostProjectionFixtureError):
        print("episodic_projection_fixture_v3:write", file=sys.stderr)
        return 2
    print(json.dumps({"case_count": 60, "fixture_sha256": fixture_sha256()}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
