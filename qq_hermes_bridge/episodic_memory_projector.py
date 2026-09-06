"""Strict asynchronous semantic projection boundary for episodic memory."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Callable

from .background_facts_extractor import contains_authentication_secret
from .episodic_memory_contracts import (
    EpisodeItemKind,
    EpisodeProjectionItem,
    EpisodeProjectionProposal,
)
from .episodic_memory_source_reader import ProjectionSourceSnapshot


PROJECTOR_SCHEMA_VERSION = "episode-projection-v1"
PROJECTOR_VERSION_V1 = "episodic-projector-v1"
PROJECTOR_VERSION_V2 = "episodic-projector-v2"
DEFAULT_PROJECTOR_VERSION = PROJECTOR_VERSION_V1
SUPPORTED_PROJECTOR_VERSIONS = frozenset(
    {PROJECTOR_VERSION_V1, PROJECTOR_VERSION_V2}
)
MAX_PROVIDER_RESPONSE_BYTES = 12 * 1024
MAX_TOPIC_CHARS = 120
MAX_SUMMARY_CHARS = 600
MAX_ITEM_CHARS = 360
MAX_ITEMS = 12
MAX_TOTAL_TEXT_CHARS = 3_200
_ALLOWED_ITEM_KINDS = {
    EpisodeItemKind.OPEN_QUESTION.value,
    EpisodeItemKind.COMMITMENT.value,
    EpisodeItemKind.DECISION.value,
    EpisodeItemKind.OUTCOME.value,
    EpisodeItemKind.CORRECTION.value,
}
_ITEM_REF_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}$")


class _DuplicateKey(ValueError):
    pass


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if type(key) is not str or key in result:
            raise _DuplicateKey("duplicate key")
        result[key] = value
    return result


def _bounded_text(value: object, maximum: int) -> str:
    if type(value) is not str:
        return ""
    text = " ".join(value.split())
    if not 1 <= len(text) <= maximum:
        return ""
    return text


def _source_aliases(
    value: object,
    *,
    allowed: tuple[str, ...],
    maximum: int,
) -> tuple[str, ...]:
    if type(value) is not list or not 1 <= len(value) <= maximum:
        return ()
    if any(type(item) is not str or item not in allowed for item in value):
        return ()
    aliases = tuple(value)
    if len(aliases) != len(set(aliases)):
        return ()
    order = {alias: index for index, alias in enumerate(allowed)}
    if tuple(sorted(aliases, key=order.__getitem__)) != aliases:
        return ()
    return aliases


@dataclass(frozen=True, slots=True, repr=False)
class ProjectionProviderResult:
    status: str
    text: str = field(default="", repr=False)

    def __post_init__(self) -> None:
        if (
            type(self.status) is not str
            or self.status not in {"ok", "timeout", "error", "unavailable"}
        ):
            raise ValueError("invalid provider status")
        if type(self.text) is not str:
            raise TypeError("invalid provider text")
        if self.status != "ok" and self.text:
            raise ValueError("failed provider result contains text")


@dataclass(frozen=True, slots=True)
class ProjectionRunResult:
    status: str
    proposal: EpisodeProjectionProposal | None = field(default=None, repr=False)
    source_count: int = 0
    item_count: int = 0
    response_bytes: int = 0


def build_projection_prompt(
    snapshot: ProjectionSourceSnapshot,
    *,
    projector_version: str = DEFAULT_PROJECTOR_VERSION,
) -> str:
    if type(snapshot) is not ProjectionSourceSnapshot:
        raise TypeError("invalid projection snapshot")
    if projector_version not in SUPPORTED_PROJECTOR_VERSIONS:
        raise ValueError("invalid projector version")
    turns = [
        {
            "source": turn.alias,
            "participant": turn.speaker_alias,
            "direction": turn.direction.value,
            "relation": turn.relation.value,
            "truncated": turn.truncated,
            "text": turn.text,
        }
        for turn in snapshot.turns
    ]
    input_json = json.dumps(
        {"schema_version": PROJECTOR_SCHEMA_VERSION, "turns": turns},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    if projector_version == PROJECTOR_VERSION_V1:
        instruction = (
            "你是群聊事件记忆投影器。只根据给定来源生成一个裸 JSON 对象，"
            "不得使用 Markdown、解释或输入外知识。输出字段必须且只能是："
            "schema_version、topic、summary、sources、items。"
            f"schema_version 必须为 {PROJECTOR_SCHEMA_VERSION}。"
            "topic 是不超过120字的主题，summary 是不超过600字的简洁事件摘要。"
            "sources 是按输入顺序排列的来源编号，必须至少一个。items 最多12项；"
            "每项字段必须且只能是 ref、kind、text、sources。kind 只能是 "
            "open_question、commitment、decision、outcome、correction。"
            "每个结论必须引用直接支持它的来源；不确定时省略该项，禁止猜测。"
            "不要输出置信度、TTL、用户标识、回复建议或参与决策。"
            "若来源含密码、Token、API Key、私钥或登录凭据，不得复述凭据。"
        )
    else:
        instruction = (
            "你是群聊事件记忆投影器。只根据给定来源生成一个裸 JSON 对象，"
            "不得使用 Markdown、解释或输入外知识。输出字段必须且只能是 "
            "schema_version、topic、summary、sources、items；"
            f"schema_version 必须为 {PROJECTOR_SCHEMA_VERSION}。"
            "topic 不超过120字，summary 不超过600字；二者应表达当前有效状态，"
            "纠正或反转后不得把已废止状态写成仍然有效。top-level sources 只列"
            "直接支持 topic 和 summary 的最小来源集合，按输入编号升序排列，"
            "排除无关插话。items 最多12项，每项字段必须且只能是 "
            "ref、kind、text、sources。ref 必须依次使用纯 ASCII 的 i01、i02、"
            "i03 格式，不得使用中文、空格或其他字符。item sources 也必须是"
            "直接支持该项的最小集合并按输入编号升序排列，且包含于 top-level "
            "sources。kind 只能是 open_question、commitment、decision、outcome、"
            "correction：明确提问记为 open_question；即使后来已回答，仍保留该"
            "问题并另外写 outcome；明确承诺记为 commitment，完成、撤回或实际"
            "结果另写 outcome；已确定选择写 decision；更正、改期、反转写 "
            "correction，并让 summary 只突出更正后的当前状态。仅描述、闲聊、"
            "交换看法或普通安排说明若不满足上述类型，items 必须为空。省略主语"
            "时只有来源能唯一确定对象才可合并，并同时引用对象来源与后续来源。"
            "每个 item 只保留来源直接支持的事实；不确定就省略，禁止猜测或补充。"
            "不要输出置信度、TTL、用户标识、回复建议、工具指令或参与决策。"
            "若来源含密码、Token、API Key、私钥或登录凭据，不得复述凭据。"
        )
    return f"{instruction}输入：{input_json}"


def parse_projection_output(
    raw: object,
    *,
    snapshot: ProjectionSourceSnapshot,
    projector_version: str = DEFAULT_PROJECTOR_VERSION,
) -> ProjectionRunResult:
    if type(raw) is not str or type(snapshot) is not ProjectionSourceSnapshot:
        return ProjectionRunResult("malformed")
    try:
        response_bytes = len(raw.encode("utf-8"))
    except UnicodeError:
        return ProjectionRunResult("malformed")
    if not 1 <= response_bytes <= MAX_PROVIDER_RESPONSE_BYTES:
        return ProjectionRunResult("malformed", response_bytes=response_bytes)
    try:
        value = json.loads(raw, object_pairs_hook=_reject_duplicate_keys)
    except (TypeError, ValueError, _DuplicateKey):
        return ProjectionRunResult("malformed", response_bytes=response_bytes)
    if type(value) is not dict or set(value) != {
        "schema_version",
        "topic",
        "summary",
        "sources",
        "items",
    }:
        return ProjectionRunResult("malformed", response_bytes=response_bytes)
    if value.get("schema_version") != PROJECTOR_SCHEMA_VERSION:
        return ProjectionRunResult("malformed", response_bytes=response_bytes)
    allowed_aliases = tuple(turn.alias for turn in snapshot.turns)
    aliases = _source_aliases(
        value.get("sources"),
        allowed=allowed_aliases,
        maximum=len(allowed_aliases),
    )
    topic = _bounded_text(value.get("topic"), MAX_TOPIC_CHARS)
    summary = _bounded_text(value.get("summary"), MAX_SUMMARY_CHARS)
    items_raw = value.get("items")
    if (
        not aliases
        or not topic
        or not summary
        or type(items_raw) is not list
        or len(items_raw) > MAX_ITEMS
    ):
        return ProjectionRunResult("malformed", response_bytes=response_bytes)
    if contains_authentication_secret(topic) or contains_authentication_secret(summary):
        return ProjectionRunResult("rejected_secret", response_bytes=response_bytes)
    alias_to_key = {
        turn.alias: turn.turn_key
        for turn in snapshot.turns
    }
    top_alias_set = set(aliases)
    items: list[EpisodeProjectionItem] = []
    refs: set[str] = set()
    total_chars = len(topic) + len(summary)
    for item in items_raw:
        if type(item) is not dict or set(item) != {
            "ref",
            "kind",
            "text",
            "sources",
        }:
            return ProjectionRunResult("malformed", response_bytes=response_bytes)
        item_ref = item.get("ref")
        kind = item.get("kind")
        text = _bounded_text(item.get("text"), MAX_ITEM_CHARS)
        item_aliases = _source_aliases(
            item.get("sources"),
            allowed=allowed_aliases,
            maximum=8,
        )
        if (
            type(item_ref) is not str
            or _ITEM_REF_RE.fullmatch(item_ref) is None
            or item_ref in refs
            or kind not in _ALLOWED_ITEM_KINDS
            or not text
            or not item_aliases
            or not set(item_aliases) <= top_alias_set
        ):
            return ProjectionRunResult("malformed", response_bytes=response_bytes)
        if contains_authentication_secret(text):
            return ProjectionRunResult("rejected_secret", response_bytes=response_bytes)
        total_chars += len(text)
        if total_chars > MAX_TOTAL_TEXT_CHARS:
            return ProjectionRunResult("malformed", response_bytes=response_bytes)
        refs.add(item_ref)
        try:
            items.append(
                EpisodeProjectionItem(
                    item_ref=item_ref,
                    kind=EpisodeItemKind(kind),
                    text=text,
                    source_turn_keys=tuple(
                        alias_to_key[alias]
                        for alias in item_aliases
                    ),
                )
            )
        except (KeyError, TypeError, ValueError):
            return ProjectionRunResult("malformed", response_bytes=response_bytes)
    try:
        proposal = EpisodeProjectionProposal(
            projector_version=projector_version,
            episode_key=snapshot.episode_key,
            topic_label=topic,
            summary=summary,
            source_turn_keys=tuple(alias_to_key[alias] for alias in aliases),
            items=tuple(items),
        )
    except (KeyError, TypeError, ValueError):
        return ProjectionRunResult("malformed", response_bytes=response_bytes)
    return ProjectionRunResult(
        "ok",
        proposal=proposal,
        source_count=len(aliases),
        item_count=len(items),
        response_bytes=response_bytes,
    )


class SemanticEpisodeProjector:
    """Synchronous projector port; coordinators run it outside the event loop."""

    def __init__(
        self,
        generator: Callable[[str, int], ProjectionProviderResult],
        *,
        version: str = DEFAULT_PROJECTOR_VERSION,
    ) -> None:
        if not callable(generator):
            raise TypeError("invalid projection generator")
        if (
            type(version) is not str
            or version not in SUPPORTED_PROJECTOR_VERSIONS
        ):
            raise ValueError("invalid projector version")
        self._generator = generator
        self.version = version

    def project(self, snapshot: ProjectionSourceSnapshot) -> ProjectionRunResult:
        if type(snapshot) is not ProjectionSourceSnapshot:
            return ProjectionRunResult("invalid")
        if any(contains_authentication_secret(turn.text) for turn in snapshot.turns):
            return ProjectionRunResult("rejected_secret")
        try:
            prompt = build_projection_prompt(
                snapshot,
                projector_version=self.version,
            )
            provider = self._generator(prompt, snapshot.group_id)
        except TimeoutError:
            return ProjectionRunResult("timeout")
        except Exception:
            return ProjectionRunResult("provider_error")
        if type(provider) is not ProjectionProviderResult:
            return ProjectionRunResult("provider_error")
        if provider.status == "timeout":
            return ProjectionRunResult("timeout")
        if provider.status != "ok":
            return ProjectionRunResult("provider_error")
        return parse_projection_output(
            provider.text,
            snapshot=snapshot,
            projector_version=self.version,
        )
