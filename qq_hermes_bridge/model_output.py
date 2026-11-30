"""Model output filters for reply generation."""
from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import Enum

from . import matching


class _NaturalnessValue(str, Enum):
    def __str__(self) -> str:
        return self.value


class NaturalnessReason(_NaturalnessValue):
    ACCEPTED = "accepted"
    EMPTY = "empty"
    REPORT_FRAMING = "report_framing"
    ASSISTANT_META = "assistant_meta"
    EXCESSIVE_LIST = "excessive_list"
    EXCESSIVE_PARAGRAPHS = "excessive_paragraphs"
    STACKED_DISCLAIMER = "stacked_disclaimer"
    SILENCE_CONTRACT = "silence_contract"
    RECENT_REPETITION = "recent_repetition"
    DETAIL_VIOLATION = "detail_violation"
    STANCE_VIOLATION = "stance_violation"
    GUARD_ERROR = "guard_error"


class NaturalnessAction(_NaturalnessValue):
    ACCEPT = "accept"
    RETRY = "retry"
    SUPPRESS = "suppress"


_NATURALNESS_ROUTES = frozenset({"direct", "proactive"})
_NATURALNESS_MODES = frozenset({
    "answer", "acknowledge", "banter", "comfort", "clarify", "disagree", "proactive",
})
_NATURALNESS_DETAILS = frozenset({"fragment", "one_sentence", "short_explanation"})
_NATURALNESS_STANCES = frozenset({"direct", "tentative", "playful", "empathetic", "neutral"})
_NATURALNESS_FACT_MODES = frozenset({"local_context", "stable_knowledge", "searched", "uncertain"})
_MAX_RECENT_NATURALNESS_OUTPUTS = 8
_MAX_RECENT_NATURALNESS_CHARS = 600


def _fixed_text(value: object, allowed: frozenset[str], field_name: str) -> str:
    if type(value) is not str or value not in allowed:
        raise ValueError(f"invalid naturalness {field_name}")
    return value


def _fixed_bool(value: object, field_name: str) -> bool:
    if type(value) is not bool:
        raise TypeError(f"naturalness {field_name} must be boolean")
    return value


def _recent_outputs(value: object) -> tuple[str, ...]:
    if type(value) not in {tuple, list}:
        raise TypeError("naturalness recent outputs must be a tuple or list")
    if len(value) > _MAX_RECENT_NATURALNESS_OUTPUTS:
        raise ValueError("too many naturalness recent outputs")
    copied = tuple(value)
    if not all(type(item) is str for item in copied):
        raise TypeError("naturalness recent outputs contain invalid values")
    return tuple(item[:_MAX_RECENT_NATURALNESS_CHARS] for item in copied)


@dataclass(frozen=True, slots=True, repr=False)
class NaturalnessContext:
    """Content-safe fixed reply contract plus bounded private repetition data."""

    route: str
    mode: str
    detail: str
    stance: str
    fact_mode: str
    list_allowed: bool = False
    max_paragraphs: int = 1
    serious_clamp: bool = False
    repetition_allowed: bool = False
    recent_bot_outputs: tuple[str, ...] = field(default=(), repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "route", _fixed_text(self.route, _NATURALNESS_ROUTES, "route"))
        object.__setattr__(self, "mode", _fixed_text(self.mode, _NATURALNESS_MODES, "mode"))
        object.__setattr__(self, "detail", _fixed_text(self.detail, _NATURALNESS_DETAILS, "detail"))
        object.__setattr__(self, "stance", _fixed_text(self.stance, _NATURALNESS_STANCES, "stance"))
        object.__setattr__(self, "fact_mode", _fixed_text(self.fact_mode, _NATURALNESS_FACT_MODES, "fact mode"))
        for name in ("list_allowed", "serious_clamp", "repetition_allowed"):
            _fixed_bool(getattr(self, name), name)
        if type(self.max_paragraphs) is not int or not 1 <= self.max_paragraphs <= 3:
            raise ValueError("invalid naturalness paragraph allowance")
        object.__setattr__(self, "recent_bot_outputs", _recent_outputs(self.recent_bot_outputs))

    def __repr__(self) -> str:
        return (
            "NaturalnessContext("
            f"route={self.route!r}, mode={self.mode!r}, detail={self.detail!r}, "
            f"stance={self.stance!r}, fact_mode={self.fact_mode!r}, "
            f"list_allowed={self.list_allowed!r}, max_paragraphs={self.max_paragraphs}, "
            f"serious_clamp={self.serious_clamp!r}, repetition_allowed={self.repetition_allowed!r}, "
            f"recent_bot_output_count={len(self.recent_bot_outputs)})"
        )


@dataclass(frozen=True, slots=True)
class NaturalnessAssessment:
    acceptable: bool
    reason: NaturalnessReason
    action: NaturalnessAction
    safe_to_finalize: bool

    def __post_init__(self) -> None:
        if type(self.acceptable) is not bool or type(self.safe_to_finalize) is not bool:
            raise TypeError("naturalness assessment flags must be boolean")
        if type(self.reason) is not NaturalnessReason or type(self.action) is not NaturalnessAction:
            raise TypeError("naturalness assessment requires fixed enums")
        if self.acceptable != (self.reason is NaturalnessReason.ACCEPTED):
            raise ValueError("inconsistent naturalness assessment")
        if self.acceptable != (self.action is NaturalnessAction.ACCEPT):
            raise ValueError("inconsistent naturalness action")


_REPORT_NARRATION_RE = re.compile(
    r"(?:根据(?:本次)?(?:搜索|检索)结果|综合(?:以上|现有)(?:资料|信息|证据)|"
    r"经(?:多源|多个来源)(?:交叉)?(?:核实|验证)|以下(?:是|为)(?:详细)?(?:分析|结论|结果)|"
    r"参考资料(?:如下|包括)|信息来源(?:如下|包括)|综上所述)",
    re.IGNORECASE,
)
_REPORT_HEADING_RE = re.compile(
    r"(?m)^\s*(?:#{1,6}\s*)?(?:搜索结果|检索结果|参考资料|信息来源|证据来源|详细分析|结论与依据|总结)\s*(?:[:：]\s*\S.*)?$",
    re.IGNORECASE,
)
_SEARCH_EVIDENCE_NARRATION_RE = re.compile(
    r"(?:搜索引擎|检索服务|证据|资料|tavily|anysearch|searxng)"
    r"\s*(?:返回|显示|表明|提供)(?:的|了|，|,|:|：|\s)",
    re.IGNORECASE,
)
_ASSISTANT_META_RE = re.compile(
    r"(?:作为(?:一个)?\s*(?:ai|人工智能|语言模型)|我是(?:一个)?\s*(?:ai|人工智能|语言模型)|"
    r"根据你(?:的|所给的)(?:指令|提示词)(?:要求)?[\s，,:\uff1a]*(?:我(?:会|将|需要|必须)|本回答)|"
    r"(?:系统|开发者)提示(?:要求|规定)我|我的回答(?:如下|是))",
    re.IGNORECASE,
)
_INTERNAL_PROCESS_RE = re.compile(
    r"(?:系统|开发者)提示(?:要求|规定)我|"
    r"根据你(?:的|所给的)(?:指令|提示词)(?:要求)?[\s，,:：]*(?:我(?:会|将|需要|必须)|本回答)",
    re.IGNORECASE,
)
_LIST_LINE_RE = re.compile(r"(?m)^\s*(?:[-*+]\s+|\d{1,2}[.)、]\s*)\S")
_SENTENCE_END_RE = re.compile(r"[。！？!?；;]+")
_DISCLAIMER_PATTERNS = (
    re.compile(r"仅供参考"),
    re.compile(r"(?:仍|还是)?以(?:官方|实际|最终)(?:消息|结果|情况|公布)?为准"),
    re.compile(r"(?:暂时|目前)?(?:无法|不能)(?:可靠)?(?:确认|确定)"),
    re.compile(r"(?:我|这边)(?:不能|无法)保证"),
    re.compile(r"不排除.{0,12}可能"),
    re.compile(r"具体情况.{0,8}(?:可能|需要|取决于)"),
)
_TEASING_RE = re.compile(
    r"(?:笑死|哈哈+|绷不住|蚌埠住|菜就多练|就这|小丑|乐子人|你可真行|又菜又爱玩)",
    re.IGNORECASE,
)
_VISIBLE_OUTPUT_CONTRACT_RE = re.compile(
    r"(?:我(?:将|会|选择)|当前(?:应当|需要))(?:保持|选择)沉默|^(?:保持|选择)沉默[。！!]?\Z|"
    r"只输出(?:空字符串|\s*<silent>\s*)|(?:输出|返回)\s*<silent>",
    re.IGNORECASE,
)


NATURALNESS_RETRY_INSTRUCTIONS: dict[NaturalnessReason, str] = {
    NaturalnessReason.EMPTY: "必须输出一条能发到群里的自然回复，不要留空。",
    NaturalnessReason.REPORT_FRAMING: "保留原答案的结论与必要依据，把口吻改成群聊自然话；不写标题式开场，也不堆来源清单。",
    NaturalnessReason.ASSISTANT_META: "输出发给群友的正文，不输出内部执行说明。",
    NaturalnessReason.EXCESSIVE_LIST: "保留关键信息，改成一两句自然话，不要分点列清单。",
    NaturalnessReason.EXCESSIVE_PARAGRAPHS: "保留答案，压成符合当前场景的一句自然短回复。",
    NaturalnessReason.STACKED_DISCLAIMER: "按当前问题回答，删去重复声明，保留影响结论的必要条件。",
    NaturalnessReason.SILENCE_CONTRACT: "直接给可发送的群聊内容，不要解释是否回复、沉默或输出格式。",
    NaturalnessReason.RECENT_REPETITION: "换一种自然说法回应当前消息，不要复用你最近说过的整句。",
    NaturalnessReason.DETAIL_VIOLATION: "保留核心意思，按当前要求缩短，不要展开成说明文。",
    NaturalnessReason.STANCE_VIOLATION: "认真接住当前语气，不要开玩笑、调侃或拱火。",
    NaturalnessReason.GUARD_ERROR: "直接给一条简短自然、可发送的群聊回复。",
}


def naturalness_retry_instruction(reason: object) -> str:
    if type(reason) is not NaturalnessReason:
        reason = NaturalnessReason.GUARD_ERROR
    return NATURALNESS_RETRY_INSTRUCTIONS.get(reason, NATURALNESS_RETRY_INSTRUCTIONS[NaturalnessReason.GUARD_ERROR])


def output_safe_when_guard_unavailable(output: object) -> bool:
    """Keep only a nonempty candidate without visible control/meta artifacts."""
    if type(output) is not str:
        return False
    text = output.strip()
    if not text:
        return False
    return not bool(
        _INTERNAL_PROCESS_RE.search(text)
        or _VISIBLE_OUTPUT_CONTRACT_RE.search(text)
        or model_wants_silent(text)
    )


def _assessment(context: NaturalnessContext, reason: NaturalnessReason, *, safe: bool = True) -> NaturalnessAssessment:
    if reason is NaturalnessReason.ACCEPTED:
        return NaturalnessAssessment(True, reason, NaturalnessAction.ACCEPT, True)
    action = NaturalnessAction.SUPPRESS if context.route == "proactive" else NaturalnessAction.RETRY
    return NaturalnessAssessment(False, reason, action, safe)


def _paragraph_count(text: str) -> int:
    return len([part for part in re.split(r"\n\s*\n+", text.strip()) if part.strip()])


def _sentence_count(text: str) -> int:
    count = len(_SENTENCE_END_RE.findall(text))
    return max(1, count + (1 if text and not _SENTENCE_END_RE.search(text[-2:]) else 0))


def _stacked_disclaimer(text: str) -> bool:
    hits = sum(len(pattern.findall(text)) for pattern in _DISCLAIMER_PATTERNS)
    return hits >= 2


def assess_naturalness(output: object, context: object) -> NaturalnessAssessment:
    """Assess soft conversational fit without rewriting or hard-cleaning output."""
    if type(context) is not NaturalnessContext:
        raise TypeError("naturalness context must be NaturalnessContext")
    if type(output) is not str:
        return _assessment(context, NaturalnessReason.GUARD_ERROR, safe=False)
    text = output.strip() if context.route == "direct" else output.strip()[:4000]
    if not text:
        return _assessment(context, NaturalnessReason.EMPTY, safe=False)
    if (
        (context.route == "proactive" and proactive_output_is_silence_decision(text))
        or _VISIBLE_OUTPUT_CONTRACT_RE.search(text)
    ):
        return _assessment(context, NaturalnessReason.SILENCE_CONTRACT, safe=False)
    if context.route == "direct":
        # The unified answer path leaves tone, stance, wording and layout to
        # the role/model. Only protocol artifacts remain an output check.
        if _INTERNAL_PROCESS_RE.search(text):
            return _assessment(context, NaturalnessReason.ASSISTANT_META, safe=False)
        return _assessment(context, NaturalnessReason.ACCEPTED)
    if _ASSISTANT_META_RE.search(text):
        return _assessment(context, NaturalnessReason.ASSISTANT_META, safe=False)
    if (
        _REPORT_NARRATION_RE.search(text)
        or _REPORT_HEADING_RE.search(text)
        or (context.fact_mode == "searched" and _SEARCH_EVIDENCE_NARRATION_RE.search(text))
    ):
        return _assessment(context, NaturalnessReason.REPORT_FRAMING)
    list_count = len(_LIST_LINE_RE.findall(text))
    # Direct answers choose their own detail and layout. These short-chat
    # heuristics must not discard explanations merely because they use steps,
    # paragraphs or more sentences than the deterministic brief anticipated.
    enforce_style_limits = context.route == "proactive"
    if enforce_style_limits and not context.list_allowed and list_count >= 3:
        return _assessment(context, NaturalnessReason.EXCESSIVE_LIST)
    if enforce_style_limits and _paragraph_count(text) > context.max_paragraphs:
        return _assessment(context, NaturalnessReason.EXCESSIVE_PARAGRAPHS)
    if _stacked_disclaimer(text):
        return _assessment(context, NaturalnessReason.STACKED_DISCLAIMER)
    if not context.repetition_allowed and context.recent_bot_outputs and proactive_output_repeats_recent_bot_wording(
        text,
        context.recent_bot_outputs,
        min_key_chars=8,
        min_ngram_chars=12,
        overlap_threshold=0.88,
    ):
        return _assessment(context, NaturalnessReason.RECENT_REPETITION)
    if (context.serious_clamp or context.stance == "empathetic" or context.mode == "comfort") and _TEASING_RE.search(text):
        return _assessment(context, NaturalnessReason.STANCE_VIOLATION)
    compact_len = len(normalize_repetition_text(text))
    sentences = _sentence_count(text)
    if enforce_style_limits and context.detail == "fragment" and (compact_len > 80 or sentences > 2):
        return _assessment(context, NaturalnessReason.DETAIL_VIOLATION)
    if enforce_style_limits and context.detail == "one_sentence":
        sentence_limit = 3 if context.fact_mode in {"searched", "uncertain"} else 2
        char_limit = 260 if context.fact_mode == "searched" else 180
        if sentences > sentence_limit or compact_len > char_limit:
            return _assessment(context, NaturalnessReason.DETAIL_VIOLATION)
    return _assessment(context, NaturalnessReason.ACCEPTED)

FALLBACK_PHRASES = [
    "我看到了不过暂时没想好怎么回",
    "我还没组织好",
    "这条我先不硬接",
    "我有点卡住了等会再说",
    "我这边卡了一下等会再试",
    "刚才没跑顺稍后再问我一次",
    "这下没处理好先缓一下",
    "我这边断了一下等会再来",
    "暂时没想好",
    "没想好怎么回",
    "还没组织好",
    "有点卡住",
    "没处理好",
]

SILENT_MARKERS = {
    "<silent>",
    "[silent]",
    "silent",
    "空字符串",
    "empty string",
    "empty",
    "无",
    "none",
    "不回复",
    "不发言",
    "不插话",
    "不需要输出",
    "不需要再输出",
    "不再输出",
    "不需要回复",
    "不需要发言",
    "不需要插话",
    "无需回复",
    "无需发言",
    "无需插话",
    "不适合插话",
    "没有新的接话点",
    "没有自然接话点",
    "没话接",
    "沉默",
    "保持沉默",
}

# Short meta outputs that describe the output contract rather than a sendable
# group message. These are kept separate from longer rationale detection so
# casual sentences containing words like "不需要回复" are not suppressed by length.
PROACTIVE_SHORT_SILENCE_DECISIONS = [
    "空的输出",
    "输出为空",
    "空输出",
    "输出空字符串",
    "只输出空字符串",
    "输出 <silent>",
    "输出<silent>",
    "只输出 <silent>",
    "只输出<silent>",
]

PROACTIVE_STANDALONE_SILENCE_DECISIONS = [
    *PROACTIVE_SHORT_SILENCE_DECISIONS,
    "保持沉默",
    "不需要插话",
    "无需插话",
    "不适合插话",
    "没有新的接话点",
    "没有自然接话点",
]

PROACTIVE_CONNECTION_POINT_PHRASES = [
    "没有新的接话点",
    "没有自然接话点",
]

PROACTIVE_INSERTION_DECISION_PHRASES = [
    "不需要插话",
    "无需插话",
    "不适合插话",
]


# Phrases that can indicate a proactive silence rationale when paired with
# internal/meta context wording.
PROACTIVE_SILENCE_DECISION_PHRASES = [
    *PROACTIVE_SHORT_SILENCE_DECISIONS,
    "不需要输出",
    "不需要再输出",
    "不再输出",
    "不需要回复",
    "无需回复",
    "不需要插话",
    "无需插话",
    "不适合插话",
    "没有新的接话点",
    "没有自然接话点",
    "没话接",
]

PROACTIVE_INTERNAL_CONTEXT_PHRASES = [
    "主动发言",
    "主动接话",
    "判断结果",
    "触发原因",
    "群友之间",
    "持续讨论",
]


def _compact_phrases(phrases: Iterable[str]) -> list[str]:
    return [matching.compact_text_key(phrase) for phrase in phrases if phrase]


_COMPACT_SILENT_MARKERS = set(_compact_phrases(SILENT_MARKERS))
_COMPACT_PROACTIVE_SHORT_SILENCE_DECISIONS = set(_compact_phrases(PROACTIVE_SHORT_SILENCE_DECISIONS))
_COMPACT_PROACTIVE_STANDALONE_SILENCE_DECISIONS = _compact_phrases(PROACTIVE_STANDALONE_SILENCE_DECISIONS)
_COMPACT_PROACTIVE_CONNECTION_POINT_PHRASES = _compact_phrases(PROACTIVE_CONNECTION_POINT_PHRASES)
_COMPACT_PROACTIVE_INSERTION_DECISION_PHRASES = _compact_phrases(PROACTIVE_INSERTION_DECISION_PHRASES)
_COMPACT_PROACTIVE_SILENCE_DECISION_PHRASES = _compact_phrases(PROACTIVE_SILENCE_DECISION_PHRASES)
_COMPACT_PROACTIVE_INTERNAL_CONTEXT_PHRASES = _compact_phrases(PROACTIVE_INTERNAL_CONTEXT_PHRASES)


def model_wants_silent(output: str) -> bool:
    """Whether the model explicitly indicated silence, including quoted variants."""
    clean = re.sub(r"[（()）「」『』\"\"''`]", "", output or "").strip().lower()
    if not clean:
        return True
    compact = matching.compact_text_key(clean)
    return compact in _COMPACT_SILENT_MARKERS or any(
        matching.exact_normalized_match(clean, marker)
        for marker in SILENT_MARKERS
    )


def proactive_output_is_silence_decision(output: str) -> bool:
    """Detect proactive silence decisions or rationale text, not group messages."""
    compact = matching.compact_text_key(output)
    if not compact:
        return True
    if model_wants_silent(output):
        return True
    if "<silent>" in compact:
        return True
    if compact in _COMPACT_PROACTIVE_SHORT_SILENCE_DECISIONS:
        return True
    has_standalone_decision = matching.contains_any_phrase(
        compact,
        _COMPACT_PROACTIVE_STANDALONE_SILENCE_DECISIONS,
        case_sensitive=False,
    )
    if has_standalone_decision and len(compact) <= 24:
        return True
    has_short_contract_phrase = matching.contains_any_phrase(
        compact,
        _COMPACT_PROACTIVE_SHORT_SILENCE_DECISIONS,
        case_sensitive=False,
    )
    if has_short_contract_phrase and len(compact) <= 20:
        return True
    has_connection_point = matching.contains_any_phrase(
        compact,
        _COMPACT_PROACTIVE_CONNECTION_POINT_PHRASES,
        case_sensitive=False,
    )
    has_insertion_decision = matching.contains_any_phrase(
        compact,
        _COMPACT_PROACTIVE_INSERTION_DECISION_PHRASES,
        case_sensitive=False,
    )
    if has_connection_point and has_insertion_decision:
        return True
    has_silence_decision = matching.contains_any_phrase(
        compact,
        _COMPACT_PROACTIVE_SILENCE_DECISION_PHRASES,
        case_sensitive=False,
    )
    if not has_silence_decision:
        return False
    return matching.contains_any_phrase(
        compact,
        _COMPACT_PROACTIVE_INTERNAL_CONTEXT_PHRASES,
        case_sensitive=False,
    )


def output_is_fallback(output: str) -> bool:
    clean = matching.compact_text_key(output, remove_punctuation=False, lower=False)
    if not clean:
        return True
    return matching.contains_any_phrase(clean, FALLBACK_PHRASES)


def proactive_output_should_suppress(output: str) -> bool:
    return output_is_fallback(output) or proactive_output_is_silence_decision(output)


_PROACTIVE_EMPTY_CONTRIBUTIONS = frozenset({
    "确实", "确实如此", "有道理", "说得对", "你说得对", "原来如此",
    "懂了", "这下懂了", "学到了", "好家伙", "总结得很好",
    "大家理性一点", "建议理性讨论", "建议大家理性讨论", "大家保持理性",
})


def proactive_output_has_no_contribution(output: object, *, response_requested: bool = False) -> bool:
    """Only whole-output empty assent; never substring-filter useful content."""
    if type(output) is not str or type(response_requested) is not bool:
        return False
    if response_requested or len(output) > 80:
        return False
    return matching.compact_text_key(output) in _PROACTIVE_EMPTY_CONTRIBUTIONS


def normalize_repetition_text(text: str) -> str:
    """Normalize generated text for conservative repeated-wording checks."""
    return matching.compact_text_key(text)


def text_ngrams(text: str, n: int = 3) -> set[str]:
    clean = normalize_repetition_text(text)
    if not clean:
        return set()
    if len(clean) <= n:
        return {clean}
    return {clean[i:i + n] for i in range(len(clean) - n + 1)}


def proactive_output_repeats_recent_bot_wording(
    output: str,
    recent_bot_outputs: Iterable[str],
    *,
    min_key_chars: int = 8,
    min_ngram_chars: int = 12,
    ngram: int = 3,
    overlap_threshold: float = 0.82,
) -> bool:
    """Return True when a proactive reply substantially repeats recent bot wording."""
    clean = normalize_repetition_text(output)
    if len(clean) < min_key_chars:
        return False

    output_ngrams = text_ngrams(clean, n=ngram) if len(clean) >= min_ngram_chars else set()
    for recent in recent_bot_outputs:
        old = normalize_repetition_text(recent)
        if len(old) < min_key_chars:
            continue
        if clean == old:
            return True
        shorter, longer = sorted((clean, old), key=len)
        if len(shorter) >= min_key_chars and shorter in longer:
            return True
        if len(clean) < min_ngram_chars or len(old) < min_ngram_chars:
            continue
        old_ngrams = text_ngrams(old, n=ngram)
        if not output_ngrams or not old_ngrams:
            continue
        overlap = len(output_ngrams & old_ngrams) / max(1, min(len(output_ngrams), len(old_ngrams)))
        if overlap >= overlap_threshold:
            return True
    return False
