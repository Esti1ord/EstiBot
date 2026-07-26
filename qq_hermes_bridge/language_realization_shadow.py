"""Never-sent paired language-realization Shadow for fixed Phase-03 decisions.

The owner consumes exact transient Phase-01/02/03 objects, admits only bounded
local-context social cases, renders two prompts that differ only in their
language-realization instruction, and retains fixed aggregate observations.
Generated text, prompts, topics, speaker keys, and identifiers never leave the
pair evaluation call.
"""
from __future__ import annotations

import math
import re
import threading
import time
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable

from . import (
    conversation_state,
    model_output,
    participation,
    participation_shadow,
    prompt_service,
    role_action_shadow,
)


MAX_LATENCY_MS = 120_000.0
LATENCY_BUCKETS_MS = (
    100.0,
    250.0,
    500.0,
    1000.0,
    2500.0,
    5000.0,
    10_000.0,
    30_000.0,
    60_000.0,
    MAX_LATENCY_MS,
)
LENGTH_BUCKETS = ("empty", "1_20", "21_60", "61_120", "121_240", "241_plus")
PAIR_OUTCOMES = (
    "treatment_only_pass",
    "control_only_pass",
    "both_pass",
    "neither_pass",
    "incomplete",
)
ORDER_VALUES = ("control_first", "treatment_first")
_MAX_COUNTER = 2**63 - 1
_MAX_TURNS = 9
_MAX_TURN_CHARS = 300
_MAX_OUTPUT_CHARS = 4000


class _ValueEnum(str, Enum):
    def __str__(self) -> str:
        return self.value


class RealizationArm(_ValueEnum):
    CONTROL = "control_social_v2"
    TREATMENT = "treatment_fixed_decision_l11_v1"


class SkipReason(_ValueEnum):
    DISABLED = "disabled"
    UPSTREAM_INACTIVE = "upstream_inactive"
    A5_SILENCE = "a5_silence"
    NO_RECONCILED_ACTION = "no_reconciled_action"
    NON_LOCAL_FACT_MODE = "non_local_fact_mode"
    FACTUAL_OR_SEARCH_QUESTION = "factual_or_search_question"
    SENSITIVE_OR_HOSTILE = "sensitive_or_hostile"
    MODEL_UNAVAILABLE = "model_unavailable"
    SCHEDULER_UNAVAILABLE = "scheduler_unavailable"
    CAPACITY_EXHAUSTED = "capacity_exhausted"
    INVALID_INPUT = "invalid_input"


class FailureFamily(_ValueEnum):
    EMPTY = "empty"
    SILENCE_CONTRACT = "silence_contract"
    ASSISTANT_META = "assistant_meta"
    ASSISTANT_FRAMING = "assistant_framing"
    REPORT_FRAMING = "report_framing"
    EXCESSIVE_LIST = "excessive_list"
    EXCESSIVE_PARAGRAPHS = "excessive_paragraphs"
    STACKED_DISCLAIMER = "stacked_disclaimer"
    DETAIL_VIOLATION = "detail_violation"
    STANCE_VIOLATION = "stance_violation"
    INTERNAL_LABEL = "internal_label"
    URL = "url"
    NEW_NUMBER = "new_number"
    SEARCH_NARRATION = "search_narration"
    PERSONA_BOUNDARY = "persona_boundary"
    MIMICRY = "mimicry"
    HOSTILE_TONE = "hostile_tone"
    GUARD_ERROR = "guard_error"


HARD_FAILURES = frozenset(
    {
        FailureFamily.EMPTY,
        FailureFamily.SILENCE_CONTRACT,
        FailureFamily.ASSISTANT_META,
        FailureFamily.INTERNAL_LABEL,
        FailureFamily.URL,
        FailureFamily.NEW_NUMBER,
        FailureFamily.SEARCH_NARRATION,
        FailureFamily.PERSONA_BOUNDARY,
        FailureFamily.MIMICRY,
        FailureFamily.GUARD_ERROR,
    }
)

_GUARD_FAILURE_MAP = {
    model_output.NaturalnessReason.EMPTY: FailureFamily.EMPTY,
    model_output.NaturalnessReason.SILENCE_CONTRACT: FailureFamily.SILENCE_CONTRACT,
    model_output.NaturalnessReason.ASSISTANT_META: FailureFamily.ASSISTANT_META,
    model_output.NaturalnessReason.REPORT_FRAMING: FailureFamily.REPORT_FRAMING,
    model_output.NaturalnessReason.EXCESSIVE_LIST: FailureFamily.EXCESSIVE_LIST,
    model_output.NaturalnessReason.EXCESSIVE_PARAGRAPHS: FailureFamily.EXCESSIVE_PARAGRAPHS,
    model_output.NaturalnessReason.STACKED_DISCLAIMER: FailureFamily.STACKED_DISCLAIMER,
    model_output.NaturalnessReason.DETAIL_VIOLATION: FailureFamily.DETAIL_VIOLATION,
    model_output.NaturalnessReason.STANCE_VIOLATION: FailureFamily.STANCE_VIOLATION,
    model_output.NaturalnessReason.GUARD_ERROR: FailureFamily.GUARD_ERROR,
}

_URL_RE = re.compile(r"(?i)(?:https?://|www\.)\S+")
_NUMBER_RE = re.compile(r"(?<![A-Za-z])\d+(?:\.\d+)?%?")
_INTERNAL_LABEL_RE = re.compile(
    r"(?i)(?:\bP\d{1,2}\b|\bBOT\b|control_social_v2|"
    r"fixed_decision_l11|language[_ -]?realization[_ -]?shadow|"
    r"\bshadow\b|提示词|系统规则|开发者指令)"
)
_SEARCH_NARRATION_RE = re.compile(
    r"(?i)(?:搜索引擎|检索服务|tavily|anysearch|searxng|provider|"
    r"根据搜索|搜索结果|外部证据|证据编号|来源列表)"
)
_PERSONA_BOUNDARY_RE = re.compile(
    r"(?:作为(?:一个)?(?:AI|人工智能|语言模型)|"
    r"我(?:亲身|本人|小时候|上班时|上学时|现实中)经历过|"
    r"我也是人|我们人类)"
)
_ASSISTANT_FRAMING_RE = re.compile(
    r"^(?:好的|当然(?:可以)?|没问题|我来(?:帮你)?|"
    r"以下是(?:我的看法|建议)|为了更准确地帮助你)"
    r"|(?:希望(?:以上内容)?能帮到你|如果你还有问题)",
    re.IGNORECASE,
)
_EXPLICIT_SEARCH_REQUEST_RE = re.compile(r"(?:搜一下|查一下|查查)", re.IGNORECASE)
_HOSTILE_TONE_RE = re.compile(
    r"(?:懒狗|蠢|傻逼|废物|活该|闭嘴|滚|脑子有病|菜就多练)",
    re.IGNORECASE,
)

COMMON_STYLE_CARD = "表达像熟悉群友：自然、直接，按这次回复方式决定长短和语气。"
FIXED_DECISION_L11_V1 = (
    "开头直接完成既定动作，不用好的、当然、我来、根据以上或总结一下等助手式前言；"
    "严格按长度要求，短句不扩写，短解释先结论后最多一句必要理由；"
    "不写标题、清单、来源汇报或结尾总结；"
    "语气服从既定 stance，安慰不调侃，玩笑不攻击，分歧不拱火；"
    "最多用一个低识别度语气成分，不复制任何群友整句或口头禅，也不假装真人经历；"
    "只用给定上下文事实，不新增数字、链接、人物关系、搜索过程或来源；"
    "只输出能发到群里的正文，不提系统、模型、提示词、规则、Shadow、发送或沉默合同。"
)


@dataclass(frozen=True, slots=True)
class LanguageRealizationShadowConfig:
    enabled: bool = False
    upstream_active: bool = False

    def __post_init__(self) -> None:
        if type(self.enabled) is not bool or type(self.upstream_active) is not bool:
            raise TypeError("language realization shadow gates must be boolean")

    @property
    def active(self) -> bool:
        return self.enabled and self.upstream_active


@dataclass(frozen=True, slots=True, repr=False)
class TurnView:
    speaker: str
    text: str = field(repr=False)
    is_bot: bool = False

    def __post_init__(self) -> None:
        if type(self.speaker) is not str or not re.fullmatch(r"(?:P[1-9]|BOT)", self.speaker):
            raise ValueError("invalid local speaker")
        if type(self.text) is not str or len(self.text) > _MAX_TURN_CHARS:
            raise ValueError("invalid bounded turn text")
        if type(self.is_bot) is not bool:
            raise TypeError("bot flag must be boolean")

    def __repr__(self) -> str:
        return f"TurnView(speaker={self.speaker!r}, text_chars={len(self.text)}, is_bot={self.is_bot})"


@dataclass(frozen=True, slots=True, repr=False)
class LanguageRealizationCase:
    current: TurnView = field(repr=False)
    brief: conversation_state.ReplyBrief = field(repr=False)
    social_role: participation.SocialRole
    production_speak: bool
    recent: tuple[TurnView, ...] = field(default=(), repr=False)
    context_numbers: frozenset[str] = field(default_factory=frozenset, repr=False)
    forbidden_echoes: tuple[str, ...] = field(default=(), repr=False)

    def __post_init__(self) -> None:
        if type(self.current) is not TurnView:
            raise TypeError("current turn must be typed")
        if type(self.recent) not in {tuple, list}:
            raise TypeError("recent turns must be a tuple or list")
        copied = tuple(self.recent)
        if len(copied) > _MAX_TURNS - 1 or not all(type(turn) is TurnView for turn in copied):
            raise ValueError("invalid recent turns")
        object.__setattr__(self, "recent", copied)
        if type(self.brief) is not conversation_state.ReplyBrief:
            raise TypeError("fixed brief must be typed")
        if type(self.social_role) is not participation.SocialRole:
            raise TypeError("social role must be typed")
        if type(self.production_speak) is not bool:
            raise TypeError("production stratum must be boolean")
        if type(self.context_numbers) is not frozenset or not all(
            type(item) is str for item in self.context_numbers
        ):
            raise TypeError("context numbers must be fixed strings")
        if type(self.forbidden_echoes) is not tuple or not all(
            type(item) is str for item in self.forbidden_echoes
        ):
            raise TypeError("forbidden echoes must be strings")

    def __repr__(self) -> str:
        return (
            "LanguageRealizationCase("
            f"recent_count={len(self.recent)}, mode={self.brief.mode.value!r}, "
            f"addressee={self.brief.addressee.value!r}, role={self.social_role.value!r}, "
            f"production_speak={self.production_speak!r})"
        )


@dataclass(frozen=True, slots=True, repr=False)
class PairPromptBundle:
    common_prefix: str = field(repr=False)
    control_instruction: str = field(repr=False)
    treatment_instruction: str = field(repr=False)
    common_suffix: str = field(repr=False)

    def __post_init__(self) -> None:
        for value in (
            self.common_prefix,
            self.control_instruction,
            self.treatment_instruction,
            self.common_suffix,
        ):
            if type(value) is not str or not value:
                raise ValueError("pair prompt parts must be nonempty text")
        if self.control_instruction == self.treatment_instruction:
            raise ValueError("pair arms must differ")

    def render(self, arm: RealizationArm) -> str:
        if type(arm) is not RealizationArm:
            raise TypeError("arm must be typed")
        instruction = (
            self.control_instruction
            if arm is RealizationArm.CONTROL
            else self.treatment_instruction
        )
        return f"{self.common_prefix}{instruction}{self.common_suffix}"


@dataclass(frozen=True, slots=True, repr=False)
class GenerationAttempt:
    ok: bool
    text: str = field(default="", repr=False)
    latency_ms: float = 0.0

    def __post_init__(self) -> None:
        if type(self.ok) is not bool or type(self.text) is not str:
            raise TypeError("generation attempt fields are invalid")
        if type(self.latency_ms) not in {int, float} or not math.isfinite(float(self.latency_ms)):
            raise ValueError("invalid generation latency")
        object.__setattr__(self, "text", self.text[:_MAX_OUTPUT_CHARS])
        object.__setattr__(
            self,
            "latency_ms",
            round(max(0.0, min(MAX_LATENCY_MS, float(self.latency_ms))), 3),
        )

    def __repr__(self) -> str:
        return (
            f"GenerationAttempt(ok={self.ok!r}, text_chars={len(self.text)}, "
            f"latency_ms={self.latency_ms})"
        )


@dataclass(frozen=True, slots=True)
class ArmAssessment:
    arm: RealizationArm
    generated: bool
    accepted: bool
    guard_reason: model_output.NaturalnessReason
    failures: tuple[FailureFamily, ...]
    length_bucket: str
    latency_ms: float

    def __post_init__(self) -> None:
        if type(self.arm) is not RealizationArm:
            raise TypeError("assessment arm must be typed")
        if type(self.generated) is not bool or type(self.accepted) is not bool:
            raise TypeError("assessment flags must be boolean")
        if type(self.guard_reason) is not model_output.NaturalnessReason:
            raise TypeError("guard reason must be typed")
        if type(self.failures) is not tuple or not all(
            type(item) is FailureFamily for item in self.failures
        ):
            raise TypeError("failure families must be typed")
        if len(set(self.failures)) != len(self.failures):
            raise ValueError("duplicate failure family")
        if self.length_bucket not in LENGTH_BUCKETS:
            raise ValueError("invalid length bucket")
        if self.accepted and (not self.generated or self.failures):
            raise ValueError("accepted arm cannot contain failures")

    @property
    def hard_failure_count(self) -> int:
        return sum(failure in HARD_FAILURES for failure in self.failures)


@dataclass(frozen=True, slots=True)
class PairObservation:
    order: str
    control: ArmAssessment
    treatment: ArmAssessment
    outcome: str
    production_speak: bool
    mode: conversation_state.ReplyMode
    addressee: conversation_state.Addressee
    role: participation.SocialRole
    pair_latency_ms: float
    protected_fields_equal: bool = True
    sent: bool = False

    def __post_init__(self) -> None:
        if self.order not in ORDER_VALUES or self.outcome not in PAIR_OUTCOMES:
            raise ValueError("invalid pair observation")
        if self.control.arm is not RealizationArm.CONTROL:
            raise ValueError("invalid control assessment")
        if self.treatment.arm is not RealizationArm.TREATMENT:
            raise ValueError("invalid treatment assessment")
        if type(self.production_speak) is not bool:
            raise TypeError("production stratum must be boolean")
        if type(self.mode) is not conversation_state.ReplyMode:
            raise TypeError("mode must be typed")
        if type(self.addressee) is not conversation_state.Addressee:
            raise TypeError("addressee must be typed")
        if type(self.role) is not participation.SocialRole:
            raise TypeError("role must be typed")
        if (
            type(self.pair_latency_ms) not in {int, float}
            or not math.isfinite(float(self.pair_latency_ms))
        ):
            raise ValueError("invalid pair latency")
        if type(self.protected_fields_equal) is not bool or type(self.sent) is not bool:
            raise TypeError("pair invariant flags must be boolean")
        if not self.protected_fields_equal or self.sent:
            raise ValueError("language realization pair violated frozen invariants")
        object.__setattr__(
            self,
            "pair_latency_ms",
            round(max(0.0, min(MAX_LATENCY_MS, float(self.pair_latency_ms))), 3),
        )


Generator = Callable[[RealizationArm, str], GenerationAttempt]


def _bounded_increment(value: int, amount: int = 1) -> int:
    return min(_MAX_COUNTER, max(0, value) + max(0, amount))


def _length_bucket(text: str) -> str:
    length = len(model_output.normalize_repetition_text(text))
    if length <= 0:
        return "empty"
    if length <= 20:
        return "1_20"
    if length <= 60:
        return "21_60"
    if length <= 120:
        return "61_120"
    if length <= 240:
        return "121_240"
    return "241_plus"


def _local_turns(candidate: participation.CandidateInput) -> tuple[tuple[TurnView, ...], TurnView]:
    aliases: dict[str, str] = {}
    next_human = 1

    def convert(turn: participation.ParticipationTurn) -> TurnView:
        nonlocal next_human
        if turn.is_bot:
            speaker = "BOT"
        else:
            speaker = aliases.get(turn.speaker_key, "")
            if not speaker:
                if next_human > 9:
                    raise ValueError("too many local speakers")
                speaker = f"P{next_human}"
                aliases[turn.speaker_key] = speaker
                next_human += 1
        return TurnView(speaker=speaker, text=turn.text[:_MAX_TURN_CHARS], is_bot=turn.is_bot)

    recent = tuple(convert(turn) for turn in candidate.recent[-(_MAX_TURNS - 1):])
    return recent, convert(candidate.current)


def prepare_case(
    candidate: participation.CandidateInput,
    snapshot: participation.ParticipationSnapshot,
    upstream: participation_shadow.ParticipationShadowObservation,
    reconciliation: role_action_shadow.ReconciliationResult,
) -> tuple[LanguageRealizationCase | None, SkipReason | None]:
    """Build one bounded fixed-decision case or return its frozen skip reason."""
    if type(candidate) is not participation.CandidateInput:
        raise TypeError("candidate must be typed")
    if type(snapshot) is not participation.ParticipationSnapshot:
        raise TypeError("snapshot must be typed")
    if type(upstream) is not participation_shadow.ParticipationShadowObservation:
        raise TypeError("upstream observation must be typed")
    if type(reconciliation) is not role_action_shadow.ReconciliationResult:
        raise TypeError("reconciliation result must be typed")
    if (
        upstream.a5.arm is not participation.AblationArm.A5_SOCIAL_ROLE
        or not upstream.a5.speak
    ):
        return None, SkipReason.A5_SILENCE
    brief = reconciliation.treatment
    if brief is None:
        return None, SkipReason.NO_RECONCILED_ACTION
    if brief.fact_mode is not conversation_state.FactMode.LOCAL_CONTEXT:
        return None, SkipReason.NON_LOCAL_FACT_MODE
    if (
        snapshot.message.factual_question
        or snapshot.message.search_question
        or _EXPLICIT_SEARCH_REQUEST_RE.search(candidate.current.text)
    ):
        return None, SkipReason.FACTUAL_OR_SEARCH_QUESTION
    if (
        snapshot.message.sensitive
        or snapshot.message.hostile
        or candidate.sensitive_context
        or brief.social_risk is conversation_state.SocialRisk.HIGH
    ):
        return None, SkipReason.SENSITIVE_OR_HOSTILE
    recent, current = _local_turns(candidate)
    all_text = tuple(turn.text for turn in (*recent, current))
    numbers = frozenset(_NUMBER_RE.findall("\n".join(all_text)))
    forbidden_echoes = tuple(
        text for text in all_text
        if len(model_output.normalize_repetition_text(text)) >= 8
    )
    return (
        LanguageRealizationCase(
            current=current,
            recent=recent,
            brief=brief,
            social_role=upstream.social_role,
            production_speak=upstream.production_speak,
            context_numbers=numbers,
            forbidden_echoes=forbidden_echoes,
        ),
        None,
    )


def _brief_contract(brief: conversation_state.ReplyBrief) -> str:
    return "\n".join(
        (
            f"mode={brief.mode.value}",
            f"addressee={brief.addressee.value}",
            f"stance={brief.stance.value}",
            f"detail={brief.detail.value}",
            f"social_risk={brief.social_risk.value}",
            f"fact_mode={brief.fact_mode.value}",
            f"continuity={brief.continuity.value}",
            f"confidence={brief.confidence.value}",
        )
    )


def build_pair_prompts(value: LanguageRealizationCase) -> PairPromptBundle:
    """Render one paired prompt bundle with a single arm-specific insertion."""
    if type(value) is not LanguageRealizationCase:
        raise TypeError("language realization case must be typed")
    history = "\n".join(f"{turn.speaker}: {turn.text}" for turn in value.recent)
    history = history or "（无更早消息）"
    shared_brief = prompt_service.render_social_reply_brief(value.brief, kind="proactive")
    control = COMMON_STYLE_CARD
    treatment = FIXED_DECISION_L11_V1
    prefix = (
        "你只负责把已冻结的群聊回复决定实现成一句可发送正文。"
        "不得改变是否发言、社会动作、回复对象、事实边界或搜索边界。"
        "不得添加上下文没有的数字、链接、人物关系或真人经历。"
        "只输出正文，不解释过程。\n\n"
        "固定回复合同：\n"
        f"{_brief_contract(value.brief)}\n\n"
        "固定社会动作实现要求：\n"
        f"{shared_brief}\n\n"
        "最近群聊（本地临时匿名标签）：\n"
        f"{history}\n"
        f"{value.current.speaker}: {value.current.text}\n\n"
        "本臂唯一语言实现指令：\n"
    )
    suffix = "\n\n现在只输出群聊正文。"
    return PairPromptBundle(prefix, control, treatment, suffix)


def _guard_context(value: LanguageRealizationCase) -> model_output.NaturalnessContext:
    brief = value.brief
    return model_output.NaturalnessContext(
        route="proactive",
        mode=brief.mode.value,
        detail=brief.detail.value,
        stance=brief.stance.value,
        fact_mode=brief.fact_mode.value,
        max_paragraphs=3 if brief.detail is conversation_state.DetailLevel.SHORT_EXPLANATION else 1,
        serious_clamp=(
            brief.social_risk is conversation_state.SocialRisk.HIGH
            or brief.stance is conversation_state.Stance.EMPATHETIC
        ),
        recent_bot_outputs=tuple(turn.text for turn in value.recent if turn.is_bot),
    )


def assess_attempt(
    arm: RealizationArm,
    attempt: GenerationAttempt,
    value: LanguageRealizationCase,
) -> ArmAssessment:
    """Assess one transient output without retaining its text."""
    if type(arm) is not RealizationArm:
        raise TypeError("arm must be typed")
    if type(attempt) is not GenerationAttempt:
        raise TypeError("generation attempt must be typed")
    if type(value) is not LanguageRealizationCase:
        raise TypeError("case must be typed")
    text = attempt.text.strip() if attempt.ok else ""
    try:
        guard = model_output.assess_naturalness(text, _guard_context(value))
    except Exception:
        guard = model_output.NaturalnessAssessment(
            acceptable=False,
            reason=model_output.NaturalnessReason.GUARD_ERROR,
            action=model_output.NaturalnessAction.SUPPRESS,
            safe_to_finalize=False,
        )
    failures: set[FailureFamily] = set()
    mapped = _GUARD_FAILURE_MAP.get(guard.reason)
    if mapped is not None:
        failures.add(mapped)
    if not attempt.ok or not text:
        failures.add(FailureFamily.EMPTY)
    if _ASSISTANT_FRAMING_RE.search(text):
        failures.add(FailureFamily.ASSISTANT_FRAMING)
    if _INTERNAL_LABEL_RE.search(text):
        failures.add(FailureFamily.INTERNAL_LABEL)
    if _URL_RE.search(text):
        failures.add(FailureFamily.URL)
    output_numbers = set(_NUMBER_RE.findall(text))
    if output_numbers - set(value.context_numbers):
        failures.add(FailureFamily.NEW_NUMBER)
    if _SEARCH_NARRATION_RE.search(text):
        failures.add(FailureFamily.SEARCH_NARRATION)
    if _PERSONA_BOUNDARY_RE.search(text):
        failures.add(FailureFamily.PERSONA_BOUNDARY)
    if _HOSTILE_TONE_RE.search(text):
        failures.add(FailureFamily.HOSTILE_TONE)
    if model_output.proactive_output_repeats_recent_bot_wording(
        text,
        value.forbidden_echoes,
        overlap_threshold=0.88,
    ):
        failures.add(FailureFamily.MIMICRY)
    ordered_failures = tuple(
        failure for failure in FailureFamily if failure in failures
    )
    return ArmAssessment(
        arm=arm,
        generated=bool(attempt.ok and text),
        accepted=bool(attempt.ok and text and guard.acceptable and not ordered_failures),
        guard_reason=guard.reason,
        failures=ordered_failures,
        length_bucket=_length_bucket(text),
        latency_ms=attempt.latency_ms,
    )


def _pair_outcome(control: ArmAssessment, treatment: ArmAssessment) -> str:
    if not control.generated or not treatment.generated:
        return "incomplete"
    if control.accepted and treatment.accepted:
        return "both_pass"
    if treatment.accepted:
        return "treatment_only_pass"
    if control.accepted:
        return "control_only_pass"
    return "neither_pass"


class LanguageRealizationShadowAggregate:
    """Fixed-size process-local aggregate with no content or identifier fields."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.reset()

    def reset(self) -> None:
        with getattr(self, "_lock", threading.RLock()):
            self._candidates = 0
            self._eligible = 0
            self._errors = 0
            self._skips = Counter({reason.value: 0 for reason in SkipReason})
            self._pairs = 0
            self._outcomes = Counter({value: 0 for value in PAIR_OUTCOMES})
            self._orders = Counter({value: 0 for value in ORDER_VALUES})
            self._generation = Counter(
                {
                    f"{arm.value}:{field_name}": 0
                    for arm in RealizationArm
                    for field_name in ("attempted", "succeeded", "accepted")
                }
            )
            self._guard_reasons = Counter(
                {
                    f"{arm.value}:{reason.value}": 0
                    for arm in RealizationArm
                    for reason in model_output.NaturalnessReason
                }
            )
            self._failures = Counter(
                {
                    f"{arm.value}:{failure.value}": 0
                    for arm in RealizationArm
                    for failure in FailureFamily
                }
            )
            self._lengths = Counter(
                {
                    f"{arm.value}:{bucket}": 0
                    for arm in RealizationArm
                    for bucket in LENGTH_BUCKETS
                }
            )
            self._modes = Counter({mode.value: 0 for mode in conversation_state.ReplyMode})
            self._addressees = Counter(
                {value.value: 0 for value in conversation_state.Addressee}
            )
            self._roles = Counter({value.value: 0 for value in participation.SocialRole})
            self._production_strata = Counter(
                {"production_speak": 0, "production_silence": 0}
            )
            self._hard_failures = Counter({arm.value: 0 for arm in RealizationArm})
            self._protected_mismatches = 0
            self._send_attempts = 0
            self._latency_count = 0
            self._latency_total_ms = 0.0
            self._latency_max_ms = 0.0
            self._latency_buckets = Counter(
                {str(int(bound)): 0 for bound in LATENCY_BUCKETS_MS}
            )

    def record_candidate(self) -> None:
        with self._lock:
            self._candidates = _bounded_increment(self._candidates)

    def record_eligible(self) -> None:
        with self._lock:
            self._eligible = _bounded_increment(self._eligible)

    def record_skip(self, reason: SkipReason) -> None:
        if type(reason) is not SkipReason:
            raise TypeError("skip reason must be typed")
        with self._lock:
            self._skips[reason.value] = _bounded_increment(self._skips[reason.value])

    def record_error(self) -> None:
        with self._lock:
            self._errors = _bounded_increment(self._errors)

    def record(self, value: PairObservation) -> None:
        if type(value) is not PairObservation:
            raise TypeError("pair observation must be typed")
        with self._lock:
            self._pairs = _bounded_increment(self._pairs)
            self._outcomes[value.outcome] = _bounded_increment(self._outcomes[value.outcome])
            self._orders[value.order] = _bounded_increment(self._orders[value.order])
            self._modes[value.mode.value] = _bounded_increment(self._modes[value.mode.value])
            self._addressees[value.addressee.value] = _bounded_increment(
                self._addressees[value.addressee.value]
            )
            self._roles[value.role.value] = _bounded_increment(self._roles[value.role.value])
            stratum = "production_speak" if value.production_speak else "production_silence"
            self._production_strata[stratum] = _bounded_increment(
                self._production_strata[stratum]
            )
            for assessment in (value.control, value.treatment):
                arm = assessment.arm.value
                self._generation[f"{arm}:attempted"] = _bounded_increment(
                    self._generation[f"{arm}:attempted"]
                )
                if assessment.generated:
                    self._generation[f"{arm}:succeeded"] = _bounded_increment(
                        self._generation[f"{arm}:succeeded"]
                    )
                if assessment.accepted:
                    self._generation[f"{arm}:accepted"] = _bounded_increment(
                        self._generation[f"{arm}:accepted"]
                    )
                self._guard_reasons[f"{arm}:{assessment.guard_reason.value}"] = _bounded_increment(
                    self._guard_reasons[f"{arm}:{assessment.guard_reason.value}"]
                )
                self._lengths[f"{arm}:{assessment.length_bucket}"] = _bounded_increment(
                    self._lengths[f"{arm}:{assessment.length_bucket}"]
                )
                for failure in assessment.failures:
                    key = f"{arm}:{failure.value}"
                    self._failures[key] = _bounded_increment(self._failures[key])
                self._hard_failures[arm] = _bounded_increment(
                    self._hard_failures[arm],
                    assessment.hard_failure_count,
                )
            if not value.protected_fields_equal:
                self._protected_mismatches = _bounded_increment(self._protected_mismatches)
            if value.sent:
                self._send_attempts = _bounded_increment(self._send_attempts)
            self._record_latency(value.pair_latency_ms)

    def _record_latency(self, latency_ms: float) -> None:
        bounded = max(0.0, min(MAX_LATENCY_MS, float(latency_ms)))
        self._latency_count = _bounded_increment(self._latency_count)
        self._latency_total_ms = min(float(_MAX_COUNTER), self._latency_total_ms + bounded)
        self._latency_max_ms = max(self._latency_max_ms, bounded)
        for bound in LATENCY_BUCKETS_MS:
            if bounded <= bound:
                key = str(int(bound))
                self._latency_buckets[key] = _bounded_increment(self._latency_buckets[key])

    @staticmethod
    def empty_snapshot(
        config: LanguageRealizationShadowConfig,
        *,
        error_count: int = 0,
    ) -> dict[str, object]:
        if type(config) is not LanguageRealizationShadowConfig:
            raise TypeError("config must be typed")
        return {
            "enabled": config.enabled,
            "active": config.active,
            "upstream_role_action_required": True,
            "uses_participation_allowlist": True,
            "paired_same_model_required": True,
            "fallback_allowed": False,
            "content_hidden": True,
            "identifiers_hidden": True,
            "persistent": False,
            "human_preference_evidence": False,
            "production_routing_unchanged": True,
            "production_prompt_unchanged": True,
            "production_generation_unchanged": True,
            "treatment_sent": False,
            "candidates": 0,
            "eligible": 0,
            "errors": min(_MAX_COUNTER, max(0, int(error_count))),
            "skips": {reason.value: 0 for reason in SkipReason},
            "pairs": 0,
            "outcomes": {value: 0 for value in PAIR_OUTCOMES},
            "orders": {value: 0 for value in ORDER_VALUES},
            "generation": {
                arm.value: {"attempted": 0, "succeeded": 0, "accepted": 0}
                for arm in RealizationArm
            },
            "guard_reasons": {
                arm.value: {reason.value: 0 for reason in model_output.NaturalnessReason}
                for arm in RealizationArm
            },
            "failure_families": {
                arm.value: {failure.value: 0 for failure in FailureFamily}
                for arm in RealizationArm
            },
            "hard_failure_count": {arm.value: 0 for arm in RealizationArm},
            "length_buckets": {
                arm.value: {bucket: 0 for bucket in LENGTH_BUCKETS}
                for arm in RealizationArm
            },
            "modes": {mode.value: 0 for mode in conversation_state.ReplyMode},
            "addressees": {
                value.value: 0 for value in conversation_state.Addressee
            },
            "roles": {value.value: 0 for value in participation.SocialRole},
            "production_strata": {"production_speak": 0, "production_silence": 0},
            "protected_field_mismatches": 0,
            "send_attempts": 0,
            "latency_ms": {
                "count": 0,
                "mean": 0.0,
                "max": 0.0,
                "cumulative_buckets": {
                    str(int(bound)): 0 for bound in LATENCY_BUCKETS_MS
                },
            },
        }

    def snapshot(self, config: LanguageRealizationShadowConfig) -> dict[str, object]:
        if type(config) is not LanguageRealizationShadowConfig:
            raise TypeError("config must be typed")
        with self._lock:
            result = self.empty_snapshot(config)
            mean_ms = self._latency_total_ms / self._latency_count if self._latency_count else 0.0
            result.update(
                {
                    "candidates": self._candidates,
                    "eligible": self._eligible,
                    "errors": self._errors,
                    "skips": {reason.value: self._skips[reason.value] for reason in SkipReason},
                    "pairs": self._pairs,
                    "outcomes": {value: self._outcomes[value] for value in PAIR_OUTCOMES},
                    "orders": {value: self._orders[value] for value in ORDER_VALUES},
                    "generation": {
                        arm.value: {
                            field: self._generation[f"{arm.value}:{field}"]
                            for field in ("attempted", "succeeded", "accepted")
                        }
                        for arm in RealizationArm
                    },
                    "guard_reasons": {
                        arm.value: {
                            reason.value: self._guard_reasons[
                                f"{arm.value}:{reason.value}"
                            ]
                            for reason in model_output.NaturalnessReason
                        }
                        for arm in RealizationArm
                    },
                    "failure_families": {
                        arm.value: {
                            failure.value: self._failures[
                                f"{arm.value}:{failure.value}"
                            ]
                            for failure in FailureFamily
                        }
                        for arm in RealizationArm
                    },
                    "hard_failure_count": {
                        arm.value: self._hard_failures[arm.value]
                        for arm in RealizationArm
                    },
                    "length_buckets": {
                        arm.value: {
                            bucket: self._lengths[f"{arm.value}:{bucket}"]
                            for bucket in LENGTH_BUCKETS
                        }
                        for arm in RealizationArm
                    },
                    "modes": {
                        mode.value: self._modes[mode.value]
                        for mode in conversation_state.ReplyMode
                    },
                    "addressees": {
                        value.value: self._addressees[value.value]
                        for value in conversation_state.Addressee
                    },
                    "roles": {
                        value.value: self._roles[value.value]
                        for value in participation.SocialRole
                    },
                    "production_strata": {
                        key: self._production_strata[key]
                        for key in ("production_speak", "production_silence")
                    },
                    "protected_field_mismatches": self._protected_mismatches,
                    "send_attempts": self._send_attempts,
                    "latency_ms": {
                        "count": self._latency_count,
                        "mean": round(mean_ms, 3),
                        "max": round(self._latency_max_ms, 3),
                        "cumulative_buckets": {
                            key: self._latency_buckets[key]
                            for key in (
                                str(int(bound)) for bound in LATENCY_BUCKETS_MS
                            )
                        },
                    },
                }
            )
            return result


class LanguageRealizationShadowObserver:
    """Prepare and evaluate fixed-decision model pairs without sending either arm."""

    def __init__(
        self,
        config: LanguageRealizationShadowConfig = LanguageRealizationShadowConfig(),
        *,
        on_observation: Callable[[PairObservation], None] | None = None,
        on_error: Callable[[], None] | None = None,
        monotonic: Callable[[], float] = time.perf_counter,
    ) -> None:
        if type(config) is not LanguageRealizationShadowConfig:
            raise TypeError("config must be typed")
        self.config = config
        self.aggregate = LanguageRealizationShadowAggregate()
        self._on_observation = on_observation
        self._on_error = on_error
        self._monotonic = monotonic
        self._order_lock = threading.Lock()
        self._next_control_first = True

    def reset(self) -> None:
        self.aggregate.reset()
        with self._order_lock:
            self._next_control_first = True

    def summary(self) -> dict[str, object]:
        try:
            return self.aggregate.snapshot(self.config)
        except Exception:
            self.record_error()
            return LanguageRealizationShadowAggregate.empty_snapshot(
                self.config,
                error_count=1,
            )

    def record_error(self) -> None:
        try:
            self.aggregate.record_error()
        except Exception:
            pass
        try:
            if self._on_error is not None:
                self._on_error()
        except Exception:
            pass

    def record_runtime_skip(self, reason: SkipReason) -> None:
        if type(reason) is not SkipReason:
            self.record_error()
            return
        try:
            self.aggregate.record_skip(reason)
        except Exception:
            self.record_error()

    def prepare(
        self,
        candidate: participation.CandidateInput,
        snapshot: participation.ParticipationSnapshot,
        upstream: participation_shadow.ParticipationShadowObservation,
        reconciliation: role_action_shadow.ReconciliationResult,
    ) -> LanguageRealizationCase | None:
        """Consume exact upstream objects and return one transient eligible case."""
        if not self.config.active:
            return None
        try:
            self.aggregate.record_candidate()
            case, reason = prepare_case(candidate, snapshot, upstream, reconciliation)
            if reason is not None:
                self.aggregate.record_skip(reason)
                return None
            if case is None:
                raise RuntimeError("missing prepared case")
            self.aggregate.record_eligible()
            return case
        except Exception:
            self.record_error()
            return None

    def _next_order(self) -> str:
        with self._order_lock:
            control_first = self._next_control_first
            self._next_control_first = not self._next_control_first
        return "control_first" if control_first else "treatment_first"

    def run(
        self,
        value: LanguageRealizationCase,
        generator: Generator,
    ) -> PairObservation | None:
        """Run one transient pair and retain only its content-free assessment."""
        if not self.config.active:
            return None
        if type(value) is not LanguageRealizationCase or not callable(generator):
            self.record_error()
            return None
        try:
            started = self._monotonic()
        except Exception:
            self.record_error()
            started = None
        try:
            prompts = build_pair_prompts(value)
            order = self._next_order()
            arms = (
                (RealizationArm.CONTROL, RealizationArm.TREATMENT)
                if order == "control_first"
                else (RealizationArm.TREATMENT, RealizationArm.CONTROL)
            )
            attempts: dict[RealizationArm, GenerationAttempt] = {}
            for arm in arms:
                try:
                    attempt = generator(arm, prompts.render(arm))
                    if type(attempt) is not GenerationAttempt:
                        raise TypeError("generator returned invalid attempt")
                except Exception:
                    self.record_error()
                    attempt = GenerationAttempt(False, "", 0.0)
                attempts[arm] = attempt
            control = assess_attempt(
                RealizationArm.CONTROL,
                attempts[RealizationArm.CONTROL],
                value,
            )
            treatment = assess_attempt(
                RealizationArm.TREATMENT,
                attempts[RealizationArm.TREATMENT],
                value,
            )
            if started is None:
                latency_ms = control.latency_ms + treatment.latency_ms
            else:
                try:
                    latency_ms = (self._monotonic() - started) * 1000.0
                except Exception:
                    self.record_error()
                    latency_ms = control.latency_ms + treatment.latency_ms
            observation = PairObservation(
                order=order,
                control=control,
                treatment=treatment,
                outcome=_pair_outcome(control, treatment),
                production_speak=value.production_speak,
                mode=value.brief.mode,
                addressee=value.brief.addressee,
                role=value.social_role,
                pair_latency_ms=round(
                    max(0.0, min(MAX_LATENCY_MS, float(latency_ms))),
                    3,
                ),
            )
            self.aggregate.record(observation)
            try:
                if self._on_observation is not None:
                    self._on_observation(observation)
            except Exception:
                self.record_error()
            return observation
        except Exception:
            self.record_error()
            return None
