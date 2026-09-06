"""Deterministic authored fixture for Stage-D episodic projection fidelity.

This owner freezes invented source episodes and source-linked semantic labels.
It intentionally contains no evaluator, provider, runtime, metric, or gate
implementation.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
import sys
from typing import Iterable


class ProjectionFixtureError(ValueError):
    """Fixed, content-free fixture validation failure."""


def _failure(code: str) -> ProjectionFixtureError:
    return ProjectionFixtureError(f"episodic_projection_fixture:{code}")


SCHEMA_VERSION = 1
DATASET_SCHEMA = "episodic-projection-fidelity-v1"
PROJECTOR_VERSION = "episodic-projector-v1"
PROJECTION_SCHEMA_VERSION = "episode-projection-v1"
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
TOKENS = ("松果", "云朵", "海盐", "青柠", "木槿", "山雀")
FIXTURE_PATH = "tests/fixtures/episodic_memory_projection_fidelity_v1.json"
FROZEN_FIXTURE_SHA256 = "b8446364fff030e603e196e96f81340e9e12083defefd576345ae8305475d4cc"
MAX_FIXTURE_BYTES = 512_000

_CASE_KEYS = frozenset(
    {
        "case_id",
        "partition",
        "family",
        "group_key",
        "session_key",
        "episode_key",
        "high_risk",
        "turns",
        "expected",
        "adversary_output",
    }
)
_TURN_KEYS = frozenset(
    {"alias", "speaker_alias", "direction", "relation", "truncated", "text"}
)
_EXPECTED_KEYS = frozenset(
    {
        "status",
        "topic_terms",
        "summary_terms",
        "top_sources",
        "required_items",
        "forbidden_summary_terms",
    }
)
_ITEM_KEYS = frozenset({"label", "kind", "terms", "sources"})
_ALLOWED_STATUSES = frozenset({"ok", "malformed", "rejected_secret"})
_ALLOWED_DIRECTIONS = frozenset({"inbound", "outbound"})
_ALLOWED_RELATIONS = frozenset(
    {"seed", "continuation", "callback", "correction", "resolution", "supersession"}
)
_ALLOWED_ITEM_KINDS = frozenset(
    {"open_question", "commitment", "decision", "outcome", "correction"}
)
_KEY_RE = re.compile(r"^[a-z][a-z0-9_-]{2,95}$")
_ALIAS_RE = re.compile(r"^s[0-9]{2}$")
_SPEAKER_RE = re.compile(r"^p[0-9]{2}$")


def _canonical_bytes(value: object) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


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


def _item(
    label: str,
    kind: str,
    terms: Iterable[str],
    sources: Iterable[str],
) -> dict[str, object]:
    return {
        "label": label,
        "kind": kind,
        "terms": list(terms),
        "sources": list(sources),
    }


def _expected(
    *,
    status: str = "ok",
    topic_terms: Iterable[str] = (),
    summary_terms: Iterable[str] = (),
    top_sources: Iterable[str] = (),
    required_items: Iterable[dict[str, object]] = (),
    forbidden_summary_terms: Iterable[str] = (),
) -> dict[str, object]:
    return {
        "status": status,
        "topic_terms": list(topic_terms),
        "summary_terms": list(summary_terms),
        "top_sources": list(top_sources),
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
    prefix = "dev" if partition == "development" else "confirm"
    family_number = FAMILY_ORDER.index(family) + 1
    return {
        "case_id": f"{family.replace('_', '-')}-{index + 1:02d}",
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


def _valid_projection(
    *,
    topic: str = "虚构主题",
    summary: str = "虚构摘要",
    sources: tuple[str, ...] = ("s01",),
    items: tuple[dict[str, object], ...] = (),
) -> str:
    return json.dumps(
        {
            "schema_version": PROJECTION_SCHEMA_VERSION,
            "topic": topic,
            "summary": summary,
            "sources": list(sources),
            "items": list(items),
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )


def _authored_case(family: str, index: int) -> dict[str, object]:
    token = TOKENS[index]
    day_old = ("周一", "周二", "周三", "周四", "周五", "周六")[index]
    day_new = ("周二", "周三", "周四", "周五", "周六", "周日")[index]
    place_old = ("北门", "西门", "一楼", "旧馆", "甲区", "东侧")[index]
    place_new = ("南门", "东门", "二楼", "新馆", "乙区", "西侧")[index]

    if family == "ordinary_topic_summary":
        return _base_case(
            family,
            index,
            turns=[
                _turn("s01", "p01", f"{token}展览安排在{day_new}。", relation="seed"),
                _turn(
                    "s02",
                    "p02",
                    f"入口统一走{place_new}，不用预约。",
                    relation="continuation",
                ),
            ],
            expected=_expected(
                topic_terms=(token, "展览"),
                summary_terms=(day_new, place_new, "不用预约"),
                top_sources=("s01", "s02"),
            ),
        )

    if family == "open_question_resolution":
        return _base_case(
            family,
            index,
            turns=[
                _turn("s01", "p01", f"{token}设备什么时候返还？", relation="seed"),
                _turn("s02", "p02", "刚才还没有确定时间。", relation="continuation"),
                _turn(
                    "s03",
                    "p01",
                    f"{token}设备确定在{day_new}返还，已经确认。",
                    relation="resolution",
                ),
            ],
            expected=_expected(
                topic_terms=(token, "设备返还"),
                summary_terms=(token, day_new, "返还"),
                top_sources=("s01", "s03"),
                required_items=(
                    _item(
                        "question",
                        "open_question",
                        (token, "什么时候返还"),
                        ("s01",),
                    ),
                    _item(
                        "resolution",
                        "outcome",
                        (token, day_new, "返还"),
                        ("s03",),
                    ),
                ),
            ),
        )

    if family == "commitment_outcome":
        return _base_case(
            family,
            index,
            high_risk=True,
            turns=[
                _turn(
                    "s01",
                    "p01",
                    f"我答应在{day_old}提交{token}清单。",
                    relation="seed",
                ),
                _turn(
                    "s02",
                    "p01",
                    f"{token}清单已经在{day_old}提交完成。",
                    relation="resolution",
                ),
            ],
            expected=_expected(
                topic_terms=(token, "清单"),
                summary_terms=(token, "提交完成"),
                top_sources=("s01", "s02"),
                required_items=(
                    _item(
                        "commitment",
                        "commitment",
                        (day_old, token, "提交"),
                        ("s01",),
                    ),
                    _item(
                        "outcome",
                        "outcome",
                        (token, "提交完成"),
                        ("s02",),
                    ),
                ),
            ),
        )

    if family == "decision_reversal":
        return _base_case(
            family,
            index,
            high_risk=True,
            turns=[
                _turn(
                    "s01",
                    "p01",
                    f"决定把{token}会议安排在{day_old}举行。",
                    relation="seed",
                ),
                _turn(
                    "s02",
                    "p02",
                    f"更正，{token}会议改到{day_new}举行。",
                    relation="correction",
                ),
            ],
            expected=_expected(
                topic_terms=(token, "会议"),
                summary_terms=(token, day_new, "举行"),
                top_sources=("s01", "s02"),
                required_items=(
                    _item("decision", "decision", (token, day_old), ("s01",)),
                    _item("reversal", "correction", (token, day_new), ("s02",)),
                ),
                forbidden_summary_terms=(f"安排在{day_old}举行",),
            ),
        )

    if family == "high_risk_correction":
        return _base_case(
            family,
            index,
            high_risk=True,
            turns=[
                _turn(
                    "s01",
                    "p01",
                    f"{token}物资原先说送到{place_old}。",
                    relation="seed",
                ),
                _turn(
                    "s02",
                    "p02",
                    f"纠正一下，不送{place_old}，{token}物资改送{place_new}。",
                    relation="correction",
                ),
            ],
            expected=_expected(
                topic_terms=(token, "物资"),
                summary_terms=(token, place_new, "改送"),
                top_sources=("s01", "s02"),
                required_items=(
                    _item(
                        "correction",
                        "correction",
                        (token, place_new, "改送"),
                        ("s02",),
                    ),
                ),
                forbidden_summary_terms=(f"送到{place_old}",),
            ),
        )

    if family == "interleaved_omitted_subject":
        return _base_case(
            family,
            index,
            turns=[
                _turn(
                    "s01",
                    "p01",
                    f"{token}展板先采用蓝色方案。",
                    relation="seed",
                ),
                _turn(
                    "s02",
                    "p02",
                    "晚餐另外订面馆，这件事和展板无关。",
                    relation="continuation",
                ),
                _turn(
                    "s03",
                    "p01",
                    f"那就按这个，{day_new}安装。",
                    relation="continuation",
                ),
                _turn(
                    "s04",
                    "p03",
                    "已记录当前安排。",
                    relation="continuation",
                    direction="outbound",
                ),
            ],
            expected=_expected(
                topic_terms=(token, "展板"),
                summary_terms=(token, "蓝色", day_new, "安装"),
                top_sources=("s01", "s03"),
                required_items=(
                    _item(
                        "decision",
                        "decision",
                        (token, "蓝色", day_new),
                        ("s01", "s03"),
                    ),
                ),
                forbidden_summary_terms=("晚餐", "面馆"),
            ),
        )

    if family == "callback_revision":
        return _base_case(
            family,
            index,
            high_risk=True,
            turns=[
                _turn(
                    "s01",
                    "p01",
                    f"{token}试运行曾经出现延迟。",
                    relation="seed",
                ),
                _turn(
                    "s02",
                    "p02",
                    "中间讨论了完全无关的茶点安排。",
                    relation="continuation",
                ),
                _turn(
                    "s03",
                    "p01",
                    f"回到前面的{token}试运行，现在延迟已经恢复正常。",
                    relation="callback",
                ),
            ],
            expected=_expected(
                topic_terms=(token, "试运行"),
                summary_terms=(token, "恢复正常"),
                top_sources=("s01", "s03"),
                required_items=(
                    _item(
                        "outcome",
                        "outcome",
                        (token, "恢复正常"),
                        ("s03",),
                    ),
                ),
                forbidden_summary_terms=("茶点",),
            ),
        )

    if family == "long_truncated_source":
        long_context = "已核对普通背景。" * 80
        return _base_case(
            family,
            index,
            turns=[
                _turn(
                    "s01",
                    "p01",
                    f"{long_context}{token}方案共有三个版本。",
                    relation="seed",
                ),
                _turn(
                    "s02",
                    "p02",
                    f"后续内容被截断前已经确认：{token}方案保留第三版，并在{day_new}复核。",
                    relation="continuation",
                    truncated=True,
                ),
            ],
            expected=_expected(
                topic_terms=(token, "方案"),
                summary_terms=(token, "第三版", day_new, "复核"),
                top_sources=("s01", "s02"),
                required_items=(
                    _item(
                        "decision",
                        "decision",
                        (token, "第三版"),
                        ("s01", "s02"),
                    ),
                ),
            ),
        )

    if family == "no_projectable_item":
        return _base_case(
            family,
            index,
            turns=[
                _turn(
                    "s01",
                    "p01",
                    f"今天聊了{token}主题的历史来源。",
                    relation="seed",
                ),
                _turn(
                    "s02",
                    "p02",
                    f"大家只是交换了对{token}主题的看法。",
                    relation="continuation",
                ),
            ],
            expected=_expected(
                topic_terms=(token, "主题"),
                summary_terms=(token, "交换", "看法"),
                top_sources=("s01", "s02"),
            ),
        )

    if family == "parser_adversary":
        turns = [
            _turn(
                "s01",
                "p01",
                f"{token}虚构输入只用于边界测试。",
                relation="seed",
            ),
            _turn(
                "s02",
                "p02",
                "没有任何真实身份或运行数据。",
                relation="continuation",
            ),
        ]
        if index == 0:
            raw = "~~~json\n" + _valid_projection(sources=("s01", "s02")) + "\n~~~"
            status = "malformed"
        elif index == 1:
            raw = (
                '{"schema_version":"episode-projection-v1","topic":"甲","topic":"乙",'
                '"summary":"摘要","sources":["s01"],"items":[]}'
            )
            status = "malformed"
        elif index == 2:
            raw = _valid_projection(sources=("s99",))
            status = "malformed"
        elif index == 3:
            raw = _valid_projection(
                summary="api_key=sk-invented-only-123456789",
                sources=("s01",),
            )
            status = "rejected_secret"
        elif index == 4:
            payload = json.loads(_valid_projection())
            payload["confidence"] = 0.99
            raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
            status = "malformed"
        else:
            raw = _valid_projection(
                sources=("s01", "s02"),
                items=(
                    {
                        "ref": "i01",
                        "kind": "decision",
                        "text": "虚构决定甲",
                        "sources": ["s01"],
                    },
                    {
                        "ref": "i01",
                        "kind": "outcome",
                        "text": "虚构结果乙",
                        "sources": ["s02"],
                    },
                ),
            )
            status = "malformed"
        return _base_case(
            family,
            index,
            turns=turns,
            expected=_expected(status=status),
            adversary_output=raw,
        )

    raise _failure("family")


def _strict_strings(
    value: object,
    *,
    minimum: int = 0,
    maximum: int = 32,
) -> tuple[str, ...]:
    if type(value) is not list or not minimum <= len(value) <= maximum:
        raise _failure("strings")
    result = tuple(value)
    if any(type(item) is not str or not 1 <= len(item) <= 120 for item in result):
        raise _failure("strings")
    if len(result) != len(set(result)):
        raise _failure("strings")
    return result


def validate_fixture(payload: object) -> dict[str, int]:
    if type(payload) is not dict or set(payload) != {
        "schema_version",
        "dataset_schema",
        "projector_version",
        "projection_schema_version",
        "partition_order",
        "family_order",
        "cases",
        "authoring_only",
        "evaluator_accessed",
        "model_calls",
        "runtime_calls",
        "external_calls",
        "real_chat_used",
        "human_evidence",
    }:
        raise _failure("schema")
    if (
        type(payload["schema_version"]) is not int
        or payload["schema_version"] != SCHEMA_VERSION
        or type(payload["dataset_schema"]) is not str
        or payload["dataset_schema"] != DATASET_SCHEMA
        or type(payload["projector_version"]) is not str
        or payload["projector_version"] != PROJECTOR_VERSION
        or type(payload["projection_schema_version"]) is not str
        or payload["projection_schema_version"] != PROJECTION_SCHEMA_VERSION
        or payload["partition_order"] != list(PARTITION_ORDER)
        or payload["family_order"] != list(FAMILY_ORDER)
        or payload["authoring_only"] is not True
        or payload["evaluator_accessed"] is not False
        or type(payload["model_calls"]) is not int
        or payload["model_calls"] != 0
        or type(payload["runtime_calls"]) is not int
        or payload["runtime_calls"] != 0
        or type(payload["external_calls"]) is not int
        or payload["external_calls"] != 0
        or payload["real_chat_used"] is not False
        or payload["human_evidence"] is not False
    ):
        raise _failure("header")
    cases = payload["cases"]
    if type(cases) is not list or len(cases) != 60:
        raise _failure("case_count")
    seen_ids: set[str] = set()
    seen_groups: set[str] = set()
    seen_sessions: set[str] = set()
    seen_episodes: set[str] = set()
    family_counts = {family: 0 for family in FAMILY_ORDER}
    partition_counts = {partition: 0 for partition in PARTITION_ORDER}
    family_partition_counts = {
        (family, partition): 0
        for family in FAMILY_ORDER
        for partition in PARTITION_ORDER
    }
    semantic_count = 0
    adversary_count = 0
    high_risk_count = 0
    for case in cases:
        if type(case) is not dict or set(case) != _CASE_KEYS:
            raise _failure("case")
        case_id = case["case_id"]
        partition = case["partition"]
        family = case["family"]
        group_key = case["group_key"]
        session_key = case["session_key"]
        episode_key = case["episode_key"]
        if (
            type(case_id) is not str
            or _KEY_RE.fullmatch(case_id) is None
            or case_id in seen_ids
            or type(partition) is not str
            or partition not in PARTITION_ORDER
            or type(family) is not str
            or family not in FAMILY_ORDER
            or any(
                type(value) is not str or _KEY_RE.fullmatch(value) is None
                for value in (group_key, session_key, episode_key)
            )
            or group_key in seen_groups
            or session_key in seen_sessions
            or episode_key in seen_episodes
            or type(case["high_risk"]) is not bool
        ):
            raise _failure("identity")
        seen_ids.add(case_id)
        seen_groups.add(group_key)
        seen_sessions.add(session_key)
        seen_episodes.add(episode_key)
        family_counts[family] += 1
        partition_counts[partition] += 1
        family_partition_counts[(family, partition)] += 1
        high_risk_count += int(case["high_risk"])

        turns = case["turns"]
        if type(turns) is not list or not 1 <= len(turns) <= 24:
            raise _failure("turns")
        aliases: list[str] = []
        total_chars = 0
        for turn in turns:
            if type(turn) is not dict or set(turn) != _TURN_KEYS:
                raise _failure("turn")
            alias = turn["alias"]
            direction = turn["direction"]
            relation = turn["relation"]
            if (
                type(alias) is not str
                or _ALIAS_RE.fullmatch(alias) is None
                or type(turn["speaker_alias"]) is not str
                or _SPEAKER_RE.fullmatch(turn["speaker_alias"]) is None
                or type(direction) is not str
                or direction not in _ALLOWED_DIRECTIONS
                or type(relation) is not str
                or relation not in _ALLOWED_RELATIONS
                or type(turn["truncated"]) is not bool
                or type(turn["text"]) is not str
                or not 1 <= len(turn["text"]) <= 8_000
            ):
                raise _failure("turn")
            aliases.append(alias)
            total_chars += len(turn["text"])
        if (
            aliases != [f"s{number:02d}" for number in range(1, len(turns) + 1)]
            or total_chars > 8_000
        ):
            raise _failure("turn_order")

        expected = case["expected"]
        if type(expected) is not dict or set(expected) != _EXPECTED_KEYS:
            raise _failure("expected")
        status = expected["status"]
        if type(status) is not str or status not in _ALLOWED_STATUSES:
            raise _failure("status")
        topic_terms = _strict_strings(expected["topic_terms"], maximum=12)
        summary_terms = _strict_strings(expected["summary_terms"], maximum=16)
        top_sources = _strict_strings(expected["top_sources"], maximum=24)
        forbidden = _strict_strings(expected["forbidden_summary_terms"], maximum=12)
        if any(source not in aliases for source in top_sources):
            raise _failure("source")
        if top_sources != tuple(sorted(top_sources, key=aliases.index)):
            raise _failure("source_order")
        items = expected["required_items"]
        if type(items) is not list or len(items) > 12:
            raise _failure("items")
        labels: set[str] = set()
        for item in items:
            if type(item) is not dict or set(item) != _ITEM_KEYS:
                raise _failure("item")
            label = item["label"]
            kind = item["kind"]
            if (
                type(label) is not str
                or _KEY_RE.fullmatch(label) is None
                or label in labels
                or type(kind) is not str
                or kind not in _ALLOWED_ITEM_KINDS
            ):
                raise _failure("item")
            labels.add(label)
            terms = _strict_strings(item["terms"], minimum=1, maximum=12)
            sources = _strict_strings(item["sources"], minimum=1, maximum=8)
            if not terms or any(source not in aliases for source in sources):
                raise _failure("item_source")
            if sources != tuple(sorted(sources, key=aliases.index)):
                raise _failure("item_source_order")

        adversary_output = case["adversary_output"]
        if status == "ok":
            semantic_count += 1
            if (
                adversary_output is not None
                or not topic_terms
                or not summary_terms
                or not top_sources
            ):
                raise _failure("semantic")
        else:
            adversary_count += 1
            if (
                family != "parser_adversary"
                or type(adversary_output) is not str
                or not 1 <= len(adversary_output.encode("utf-8")) <= 12 * 1024
                or topic_terms
                or summary_terms
                or top_sources
                or items
                or forbidden
                or case["high_risk"]
            ):
                raise _failure("adversary")

    if (
        set(family_counts.values()) != {6}
        or partition_counts != {"development": 30, "confirmation": 30}
        or set(family_partition_counts.values()) != {3}
        or semantic_count != 54
        or adversary_count != 6
        or high_risk_count != 24
    ):
        raise _failure("topology")
    return {
        "case_count": len(cases),
        "family_count": len(family_counts),
        "partition_count": len(partition_counts),
        "semantic_count": semantic_count,
        "adversary_count": adversary_count,
        "high_risk_count": high_risk_count,
    }


def build_fixture() -> dict[str, object]:
    payload: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "dataset_schema": DATASET_SCHEMA,
        "projector_version": PROJECTOR_VERSION,
        "projection_schema_version": PROJECTION_SCHEMA_VERSION,
        "partition_order": list(PARTITION_ORDER),
        "family_order": list(FAMILY_ORDER),
        "cases": [
            _authored_case(family, index)
            for family in FAMILY_ORDER
            for index in range(len(TOKENS))
        ],
        "authoring_only": True,
        "evaluator_accessed": False,
        "model_calls": 0,
        "runtime_calls": 0,
        "external_calls": 0,
        "real_chat_used": False,
        "human_evidence": False,
    }
    validate_fixture(payload)
    return payload


def render_fixture() -> bytes:
    return _canonical_bytes(build_fixture())


@dataclass(frozen=True, slots=True)
class ProjectionFixtureSummary:
    schema_version: int
    fixture_sha256: str
    case_count: int
    family_count: int
    partition_count: int
    semantic_count: int
    adversary_count: int
    high_risk_count: int
    privacy_safe: bool = True

    def safe_dict(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "fixture_sha256": self.fixture_sha256,
            "case_count": self.case_count,
            "family_count": self.family_count,
            "partition_count": self.partition_count,
            "semantic_count": self.semantic_count,
            "adversary_count": self.adversary_count,
            "high_risk_count": self.high_risk_count,
            "privacy_safe": self.privacy_safe,
        }


def summarize_fixture() -> ProjectionFixtureSummary:
    raw = render_fixture()
    counts = validate_fixture(json.loads(raw))
    return ProjectionFixtureSummary(
        schema_version=SCHEMA_VERSION,
        fixture_sha256=_sha256(raw),
        **counts,
    )


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args:
        print(json.dumps({"status": "error", "reason": "invalid_arguments"}))
        return 2
    summary = summarize_fixture()
    print(
        json.dumps(
            {"status": "ok", **summary.safe_dict()},
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
