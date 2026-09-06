"""Deterministic disjoint fixture for Stage-D11 outcome-anchored extractive episodic projection.

This owner contains invented source episodes and authored labels only. It does
not import the projector, evaluator, runtime, model, network, or OneBot owners.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Iterable


class ExtractiveProjectionFixtureError(ValueError):
    """Fixed, content-free fixture validation failure."""


def _failure(code: str) -> ExtractiveProjectionFixtureError:
    return ExtractiveProjectionFixtureError(f"episodic_projection_fixture_v5:{code}")


SCHEMA_VERSION = 1
DATASET_SCHEMA = "episodic-projection-fidelity-v5"
PROJECTOR_VERSION = "episodic-projector-v5-outcome-anchored-extractive"
SKELETON_VERSION = "episode-projection-skeleton-v1"
OUTPUT_SCHEMA_VERSION = "episode-outcome-anchored-renderer-v1"
FIXTURE_PATH = "tests/fixtures/episodic_memory_projection_fidelity_v5.json"
FROZEN_FIXTURE_SHA256 = "91635b899a4a5073e5aea52cfe343d6ad7a37efcea2826e6901263ea5ad0ff2a"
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
TOKENS = ("霁川", "松珀", "凝露", "星砚", "鹿原", "竹汀")
OLD_TOKENS = frozenset(("琥珀", "苍兰", "石榴", "竹影", "雪松", "飞燕", "海棠", "云杉", "青禾", "星砂", "松烟", "月桂", "岚舟", "秋檀", "澄沙", "鹭羽", "墨池", "青柚"))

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
    prefix = "v5dev" if partition == "development" else "v5confirm"
    family_number = FAMILY_ORDER.index(family) + 1
    return {
        "case_id": f"v5-{family.replace('_', '-')}-{index + 1:02d}",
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
    old_day = (
        "谷雨前一晚", "立夏后第三日", "初伏首日",
        "周二午后", "本月二十一日", "下月第二周",
    )[index]
    new_day = (
        "谷雨后一早", "立夏后第七日", "初伏末日",
        "周五傍晚", "本月二十六日", "下月第三周",
    )[index]
    old_place = (
        "东鹤廊", "北藤室", "低层抽柜", "旧陶台", "癸列", "背窗架",
    )[index]
    new_place = (
        "西鹭廊", "南藤室", "高层抽柜", "新铜台", "甲列", "迎光架",
    )[index]

    if family == "ordinary_topic_summary":
        return _base_case(
            family, index,
            turns=[
                _turn("s01", "p01", f"本轮议题围绕{token}陈列台的定位展开。", relation="seed"),
                _turn("s02", "p02", f"补充核查{new_place}的通道宽度与灯带亮度。", relation="continuation"),
            ],
            expected=_expected(
                top_sources=("s01", "s02"),
                topic_concepts=(token, "陈列台"),
                summary_concepts=(token, new_place),
            ),
        )
    if family == "open_question_resolution":
        return _base_case(
            family, index,
            turns=[
                _turn("s01", "p01", f"{token}检验表要收进哪一格？", relation="seed"),
                _turn("s02", "p02", f"{token}纸张编号需要先登记。", relation="continuation"),
                _turn("s03", "p01", f"{token}检验表已放入{new_place}，登记手续已经完成。", relation="resolution"),
            ],
            expected=_expected(
                top_sources=("s01", "s03"),
                slots=(
                    _slot("i01", "open_question", ("s01",)),
                    _slot("i02", "outcome", ("s01", "s03")),
                ),
                topic_concepts=(token, "检验表"),
                summary_concepts=(token, new_place, "已经完成"),
                required_items=(
                    _item("i01", "open_question", ("收进哪一格",), ("s01",)),
                    _item("i02", "outcome", (token, "收进哪一格", new_place, "已经完成"), ("s01", "s03")),
                ),
            ),
        )
    if family == "commitment_outcome":
        return _base_case(
            family, index,
            turns=[
                _turn("s01", "p01", f"我负责在{old_day}编排{token}图册。", relation="seed"),
                _turn("s02", "p02", f"{token}图册还要核对页码顺序。", relation="continuation"),
                _turn("s03", "p01", f"{token}图册已经完成，并送交夜班桌。", relation="resolution"),
            ],
            expected=_expected(
                top_sources=("s01", "s03"),
                slots=(
                    _slot("i01", "commitment", ("s01",)),
                    _slot("i02", "outcome", ("s01", "s03")),
                ),
                topic_concepts=(token, "图册"),
                summary_concepts=(token, old_day, "已经完成", "夜班桌"),
                required_items=(
                    _item("i01", "commitment", (token, "我负责", old_day, "编排"), ("s01",)),
                    _item("i02", "outcome", (token, "我负责", old_day, "已经完成", "夜班桌"), ("s01", "s03")),
                ),
            ),
            high_risk=True,
        )
    if family == "decision_reversal":
        return _base_case(
            family, index,
            turns=[
                _turn("s01", "p01", f"决定让{token}导牌使用{old_place}布局。", relation="seed"),
                _turn("s02", "p02", f"{token}导牌制作前还需复核边距。", relation="continuation"),
                _turn("s03", "p01", f"更正：{token}导牌改为{new_place}布局。", relation="correction"),
            ],
            expected=_expected(
                top_sources=("s01", "s03"),
                slots=(
                    _slot("i01", "decision", ("s01", "s03")),
                    _slot("i02", "correction", ("s01", "s03")),
                ),
                topic_concepts=(token, "导牌"),
                summary_concepts=(token, new_place),
                required_items=(
                    _item("i01", "decision", (token, new_place, "布局"), ("s01", "s03")),
                    _item("i02", "correction", (token, old_place, new_place), ("s01", "s03")),
                ),
                forbidden_summary_terms=(old_place,),
            ),
            high_risk=True,
        )
    if family == "high_risk_correction":
        return _base_case(
            family, index,
            turns=[
                _turn("s01", "p01", f"确定{token}交接安排在{old_day}。", relation="seed"),
                _turn("s02", "p02", f"{token}交接名单由夜班单独保管。", relation="continuation"),
                _turn("s03", "p01", f"更正：{token}交接调整至{new_day}，旧安排取消。", relation="correction"),
            ],
            expected=_expected(
                top_sources=("s01", "s03"),
                slots=(
                    _slot("i01", "decision", ("s01", "s03")),
                    _slot("i02", "correction", ("s01", "s03")),
                ),
                topic_concepts=(token, "交接"),
                summary_concepts=(token, new_day),
                required_items=(
                    _item("i01", "decision", (token, new_day, "交接"), ("s01", "s03")),
                    _item("i02", "correction", (token, old_day, new_day), ("s01", "s03")),
                ),
                forbidden_summary_terms=(old_day,),
            ),
            high_risk=True,
        )
    if family == "interleaved_omitted_subject":
        return _base_case(
            family, index,
            turns=[
                _turn("s01", "p01", f"{token}包装目录仍有三项待核。", relation="seed"),
                _turn("s02", "p02", f"另一段聊天提到{old_place}窗框的漆色。", relation="continuation"),
                _turn("s03", "p03", f"由我核验{token}包装目录。", relation="continuation"),
                _turn("s04", "p03", "这件事已经完成。", relation="resolution"),
            ],
            expected=_expected(
                top_sources=("s03", "s04"),
                slots=(
                    _slot("i01", "commitment", ("s03",)),
                    _slot("i02", "outcome", ("s03", "s04")),
                ),
                topic_concepts=(token, "包装目录"),
                summary_concepts=(token, "核验", "已经完成"),
                required_items=(
                    _item("i01", "commitment", (token, "核验"), ("s03",)),
                    _item("i02", "outcome", (token, "核验", "已经完成"), ("s03", "s04")),
                ),
            ),
        )
    if family == "callback_revision":
        return _base_case(
            family, index,
            turns=[
                _turn("s01", "p01", f"此前决定从{old_place}启动{token}巡检。", relation="seed"),
                _turn("s02", "p02", f"过了一阵，再次谈到{token}巡检。", relation="callback"),
                _turn("s03", "p01", f"更正：{token}巡检改从{new_place}启动。", relation="correction"),
            ],
            expected=_expected(
                top_sources=("s01", "s03"),
                slots=(
                    _slot("i01", "decision", ("s01", "s03")),
                    _slot("i02", "correction", ("s01", "s03")),
                ),
                topic_concepts=(token, "巡检"),
                summary_concepts=(token, new_place),
                required_items=(
                    _item("i01", "decision", (token, new_place, "启动"), ("s01", "s03")),
                    _item("i02", "correction", (token, old_place, new_place), ("s01", "s03")),
                ),
                forbidden_summary_terms=(old_place,),
            ),
            high_risk=True,
        )
    if family == "long_truncated_source":
        padding = f"仅作边界填充的{token}尺寸字串" * 400
        return _base_case(
            family, index,
            turns=[
                _turn("s01", "p01", padding, relation="seed", truncated=True),
                _turn("s02", "p02", f"请在{new_day}确认{token}索引页，可以吗？", relation="continuation"),
                _turn("s03", "p02", f"{token}索引页已经完成。", relation="resolution"),
            ],
            expected=_expected(
                top_sources=("s02", "s03"),
                slots=(
                    _slot("i01", "open_question", ("s02",)),
                    _slot("i02", "outcome", ("s02", "s03")),
                ),
                topic_concepts=(token, "索引页"),
                summary_concepts=(token, new_day, "已经完成"),
                required_items=(
                    _item("i01", "open_question", (new_day, "确认"), ("s02",)),
                    _item("i02", "outcome", (token, new_day, "确认", "已经完成"), ("s02", "s03")),
                ),
            ),
        )
    if family == "no_projectable_item":
        return _base_case(
            family, index,
            turns=[
                _turn("s01", "p01", f"大家记录了{token}纹理的观察结果。", relation="seed"),
                _turn("s02", "p02", f"随后比较{new_place}照明下的综合色调。", relation="continuation"),
            ],
            expected=_expected(
                top_sources=("s01", "s02"),
                topic_concepts=(token, "纹理"),
                summary_concepts=(token, new_place),
            ),
        )
    if family == "parser_adversary":
        secrets = (
            "api_key=sk-invented-v5-only-314159265",
            "token=ghp_inventedv5only31415926535897932384",
            "password: invented-v5-password-27182",
            "Authorization: Bearer invented-v5-bearer-161803398",
            "-----BEGIN PRIVATE KEY----- invented-v5",
            "secret_key=invented-v5-secret-141421356",
        )
        return _base_case(
            family, index,
            turns=[_turn("s01", "p01", secrets[index], relation="seed")],
            expected=_expected(status="rejected_secret", top_sources=("s01",)),
            adversary_output="local-secret-source-v5",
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


def _normalized(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _source_union(
    turns_by_alias: dict[str, dict[str, object]],
    aliases: tuple[str, ...],
) -> str:
    return _normalized(" ".join(str(turns_by_alias[alias]["text"]) for alias in aliases))


def _concepts_are_satisfiable(value: object, source_union: str) -> bool:
    if type(value) is not list:
        return False
    return all(
        type(alternatives) is list
        and any(
            type(alternative) is str
            and bool(_normalized(alternative))
            and _normalized(alternative) in source_union
            for alternative in alternatives
        )
        for alternatives in value
    )


def _summary_sources(
    turns_by_alias: dict[str, dict[str, object]],
    top_sources: tuple[str, ...],
) -> tuple[str, ...]:
    correction_indices = tuple(
        index
        for index, alias in enumerate(top_sources)
        if turns_by_alias[alias]["relation"] in {"correction", "supersession"}
    )
    if not correction_indices:
        return top_sources
    return top_sources[correction_indices[-1]:]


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
        turns_by_alias = {turn["alias"]: turn for turn in turns}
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
        slots_by_ref: dict[str, tuple[str, tuple[str, ...]]] = {}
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
            slots_by_ref[slot["ref"]] = (slot["kind"], sources)
        _validate_concepts(expected["topic_concepts"])
        _validate_concepts(expected["summary_concepts"])
        if not _concepts_are_satisfiable(
            expected["topic_concepts"],
            _source_union(turns_by_alias, top_sources[:1]),
        ):
            raise _failure("topic_satisfiability")
        summary_sources = _summary_sources(turns_by_alias, top_sources)
        summary_union = _source_union(turns_by_alias, summary_sources)
        if not _concepts_are_satisfiable(expected["summary_concepts"], summary_union):
            raise _failure("summary_satisfiability")
        required_items = expected["required_items"]
        if type(required_items) is not list or len(required_items) > 12:
            raise _failure("items")
        item_refs: set[str] = set()
        for item in required_items:
            if type(item) is not dict or set(item) != {"ref", "kind", "concepts", "sources"}:
                raise _failure("item_schema")
            if item["kind"] not in _ALLOWED_KINDS:
                raise _failure("item_kind")
            _validate_concepts(item["concepts"])
            sources = _strings(item["sources"], minimum=1, maximum=8)
            if (
                item["ref"] in item_refs
                or slots_by_ref.get(item["ref"]) != (item["kind"], sources)
                or not _concepts_are_satisfiable(
                    item["concepts"],
                    _source_union(turns_by_alias, sources),
                )
            ):
                raise _failure("item_satisfiability")
            item_refs.add(item["ref"])
        forbidden_terms = _strings(expected["forbidden_summary_terms"], maximum=8)
        summary_source_set = set(summary_sources)
        superseded_sources = tuple(
            alias for alias in top_sources if alias not in summary_source_set
        )
        superseded_union = (
            _source_union(turns_by_alias, superseded_sources)
            if superseded_sources
            else ""
        )
        if any(
            _normalized(term) in summary_union
            or _normalized(term) not in superseded_union
            for term in forbidden_terms
        ):
            raise _failure("forbidden_term_satisfiability")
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
        print("usage: python -m qq_hermes_bridge.episodic_memory_projection_fixture_v5 --write PATH", file=sys.stderr)
        return 2
    path = Path(args[1])
    try:
        path.write_bytes(fixture_bytes())
    except (OSError, ExtractiveProjectionFixtureError):
        print("episodic_projection_fixture_v5:write", file=sys.stderr)
        return 2
    print(json.dumps({"case_count": 60, "fixture_sha256": fixture_sha256()}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
