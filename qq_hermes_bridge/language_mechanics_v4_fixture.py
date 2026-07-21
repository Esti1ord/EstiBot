"""Pure Phase-17F V4 authored group-chat language-mechanics fixture owner.

The owner is deliberately incapable of filesystem, repository, CLI, model,
runtime, search, QQ, network, process, or predecessor-fixture access.  It builds
new deterministic objects and canonical bytes from locally authored V4 banks.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import re

from . import language_mechanics_v2_canonical as canonical


PROTOCOL_COMMIT = "4ffe4a52b48545a50b45ef1f46c9f7afe403cc1d"
PROTOCOL_GIT_BLOB = "e215d893ec2bcbbceb872c997cbcf2e3a01dd569"
PROTOCOL_ANCHOR_COMMIT = "116eeacbf337356ea85bd632a12c90ebc1a87566"
PROTOCOL_ANCHOR_GIT_BLOB = "f2c5976b3bae70e8ca64f05a0eb8b08b2065f4ea"
CORRECTION_COMMIT = "3fc5b119688a5091c132d3576eeca3546f7cdccb"
CORRECTION_GIT_BLOB = "ae79e775ce09ae25987db0be3a36c867b362e3ad"
CORRECTION_ANCHOR_COMMIT = "cf21ea2248e913395216329048fea317a0d0125d"
CORRECTION_ANCHOR_GIT_BLOB = "fb6b101935b4117a80bc92307e22df54a87ddd63"
LIFECYCLE_AUDIT_COMMIT = "14bdd04293745cd8a17751a1055a51cbb12d73cb"
LIFECYCLE_AUDIT_GIT_BLOB = "869e7c839e87188cdeb4d153403f8454ce507332"
CANONICAL_SOURCE_COMMIT = "075976bdb1198147a293fe870ead6b4ee1ac2076"
CANONICAL_OWNER_GIT_BLOB = "2daf5935879491bddf8496c8828d6d407d91517b"
INDEX_SOURCE_COMMIT = "ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2"
INDEX_OWNER_GIT_BLOB = "8a0ac40aa745d628c9aa8b980a5c33f092dbd4af"
INDEX_CONFORMANCE_SHA256 = "250e1077d9870a2d831d685e78502da8dd1af7f742efcce3b105e5de9048117a"
INDEX_CONFORMANCE_GIT_BLOB = "9f754a4b144dded086cda74367e625279500c79e"

FIXTURE_IMPLEMENTATION_COMMIT = "82b09de1714e09f2658069889df4c052b79a8b9b"
FIXTURE_IMPLEMENTATION_OWNER_GIT_BLOB = "7a71332b5a556e8c84c4659c14a88a37376d16c0"
FIXTURE_IMPLEMENTATION_TEST_GIT_BLOB = "ca05108b407846e258dacea583fad73c2452ef9d"
FIXTURE_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "bf7c27a3d521172e65e5b1c39b37584040629249"
FIXED_PUBLICATION_AUTHORIZED = False

AUTHORING_SEED = 2026072801
RANK_DOMAIN = "language-mechanics-v4|authoring-v1"

PARTITIONS = ("development", "selection", "final")
PARTITION_CODES = {"development": "d", "selection": "s", "final": "f"}
PARTITION_OFFSETS = {"development": 0, "selection": 1, "final": 2}
CONDITION_ORDER = ("V4_00", "V4_10", "V4_01", "V4_11", "V4_X", "V4_M")
FAMILY_ORDER = (
    "direct_factual_answer",
    "social_acknowledgement",
    "elliptical_follow_up",
    "local_correction_repair",
    "teasing_banter_response",
    "venting_acknowledgement",
    "comfort_support",
    "respectful_disagreement",
    "ambiguous_reference_clarification",
    "technical_explanation",
    "search_evidence_answer",
    "proactive_boundary",
)
LENGTH_ORDER = ("fragment", "one_sentence", "short_explanation")
CONCISE_OPERATION_ORDER = ("remove_scaffold", "compress_clause", "reorder_answer_first")
CONTEXT_ORDER = ("direct_reply", "reply_chain_repair", "multiparty_reference")
STYLE_DIFFICULTY_ORDER = ("easy", "medium", "hard")
STYLE_AXIS_ORDER = ("opener", "connector", "ending")

PARTITION_SCHEDULES = {
    "development": {
        "length_band": (40, 40, 40),
        "concise_operation": (40, 40, 40),
        "context_topology": (40, 40, 40),
        "style_difficulty": (40, 40, 40),
        "uncertainty_applicable": 24,
    },
    "selection": {
        "length_band": (32, 48, 40),
        "concise_operation": (48, 32, 40),
        "context_topology": (32, 48, 40),
        "style_difficulty": (48, 40, 32),
        "uncertainty_applicable": 28,
    },
    "final": {
        "length_band": (48, 32, 40),
        "concise_operation": (32, 48, 40),
        "context_topology": (48, 32, 40),
        "style_difficulty": (32, 40, 48),
        "uncertainty_applicable": 32,
    },
}
SILENCE_GROUPS = {
    "development": (0, 3, 6, 9),
    "selection": (1, 4, 7, 9),
    "final": (2, 5, 6, 8),
}
CONFIDENCE_GROUPS = {
    "development": {"high": (0, 3, 6, 9), "medium": (1, 4, 7), "low": (2, 5, 8)},
    "selection": {"high": (1, 4, 7), "medium": (0, 3, 6, 9), "low": (2, 5, 8)},
    "final": {"high": (0, 2, 5, 8), "medium": (1, 4, 7, 9), "low": (3, 6)},
}

PARTITION_SCHEMA = "language-mechanics-v4-partition-v1"
MANIFEST_SCHEMA = "language-mechanics-v4-manifest-v1"
STYLE_CARD_SCHEMA = "language-mechanics-v4-style-card-v1"
CONTEXT_SCHEMA = "language-mechanics-v4-context-v1"
TARGET_SCHEMA = "language-mechanics-v4-target-v1"
CANDIDATE_SCHEMA = "language-mechanics-v4-candidate-v1"

STYLE_CARD_DOMAIN = "language-mechanics-v4:style-card:v1"
CONTEXT_DOMAIN = "language-mechanics-v4:context:v1"
TARGET_DOMAIN = "language-mechanics-v4:target:v1"
CANDIDATE_DOMAIN = "language-mechanics-v4:candidate:v1"
PARTITION_DOMAINS = {
    "development": "language-mechanics-v4:partition:development:v1",
    "selection": "language-mechanics-v4:partition:selection:v1",
    "final": "language-mechanics-v4:partition:final:v1",
}
MANIFEST_DOMAIN = "language-mechanics-v4:manifest:v1"

ERROR_CODE_ORDER = (
    "fixture_v4:type",
    "fixture_v4:upstream",
    "fixture_v4:schema",
    "fixture_v4:canonical",
    "fixture_v4:token",
    "fixture_v4:topology",
    "fixture_v4:context",
    "fixture_v4:schedule",
    "fixture_v4:style",
    "fixture_v4:condition_isolation",
    "fixture_v4:partition_isolation",
    "fixture_v4:freshness",
    "fixture_v4:privacy",
    "fixture_v4:manifest",
    "fixture_v4:bytes_mismatch",
)

ZERO_COUNT_KEYS = (
    "old_fixture_imports",
    "old_fixture_paths",
    "old_fixture_reads",
    "old_source_bank_reads",
    "old_selection_reads",
    "old_final_reads",
    "model_calls",
    "runtime_calls",
    "search_calls",
    "ocr_calls",
    "onebot_qq_calls",
    "network_calls",
    "thread_calls",
    "process_calls",
    "subprocess_calls",
    "private_input_reads",
)
FALSE_CLAIM_KEYS = (
    "language_mechanics_evidence",
    "model_generated_evidence",
    "human_preference_evidence",
    "real_group_evidence",
    "runtime_evidence",
    "production_improvement_evidence",
    "selection_mechanics_evidence",
    "final_mechanics_evidence",
)

_TOKEN_RE = re.compile(r"z4[a-z]_[dsf]_[a-z0-9_]{1,24}\Z")
_FORBIDDEN_TEXT = ("http://", "https://", ".env", "/home/", "qq号", "apikey", "api_key")

_GROUP_THEMES = {
    "development": ("松针", "纸鸢", "青柠", "陶杯", "溪石", "木窗", "麦穗", "云杉", "灯芯", "银杏"),
    "selection": ("潮汐", "风铃", "白瓷", "藤叶", "海盐", "雨棚", "柚木", "砂砾", "燕麦", "月桂"),
    "final": ("星砂", "木槿", "涟漪", "苔痕", "竹影", "橘灯", "雪松", "棉云", "石榴", "湖蓝"),
}
_FAMILY_TOPICS = ("进度", "回应", "后续", "修正", "玩笑", "吐槽", "安慰", "分歧", "指代", "步骤", "证据", "时机")
_ANSWER_PATTERNS = (
    "{topic}先按当前结论处理",
    "这句{topic}回应到位了",
    "后面接着看{topic}",
    "这里要改成{topic}的新说法",
    "这波{topic}确实有点好笑",
    "听着{topic}就挺折腾的",
    "先缓一缓，{topic}还能处理",
    "我对{topic}的判断不太一样",
    "你问的是{topic}这一项",
    "{topic}分两步做更稳",
    "现有证据更支持{topic}",
    "这会儿接{topic}正合适",
)
_SUPPORT_PATTERNS = (
    "前面的条件已经对上",
    "不用再补一层客套",
    "上一轮留下的线索还在",
    "刚才那处口径确实冲突",
    "语气轻一点就不会顶人",
    "这种来回最消耗耐心",
    "先把最急的一件放下来",
    "两边依据并不完全一致",
    "另外两个对象都不符合",
    "先确认输入再执行下一步",
    "来源之间没有出现冲突",
    "当前话题还没有被别人接走",
)
_REPLY_ACTS = (
    "answer",
    "acknowledge",
    "continue",
    "correct",
    "banter",
    "validate_vent",
    "comfort",
    "disagree_respectfully",
    "clarify_reference",
    "explain",
    "answer_with_evidence",
    "proactive_comment",
)

_OPENER_LEFT = ("先", "直接", "简单", "顺手", "认真", "粗略", "大概", "明确", "稳妥", "省事", "快速", "坦白")
_OPENER_RIGHT = ("说结论", "讲重点", "给答案", "捋一下", "回一句", "说判断", "讲清楚", "报结果", "提重点", "说看法")
_CONNECTOR_LEFT = ("而且", "不过", "再说", "顺着", "同时", "另外", "反过来", "细看", "接着", "其实", "所以", "于是")
_CONNECTOR_RIGHT = ("这点", "这里", "这一层", "这一步", "这个口径", "这个方向", "这条线", "这部分", "这个判断", "这个细节")
_ENDING_LEFT = ("就这样", "先这么办", "差不多了", "到这里", "这就够了", "先按这个", "暂时这样", "稳一点", "别绕了", "先收住", "可以落地", "就按这版")
_ENDING_RIGHT = ("吧", "就行", "哈", "啦", "更稳", "正好", "不折腾", "挺合适", "没问题", "够用了")


class LanguageMechanicsV4FixtureError(ValueError):
    __slots__ = ("code",)

    def __init__(self, code: str) -> None:
        if type(code) is not str or code not in ERROR_CODE_ORDER:
            code = "fixture_v4:type"
        self.code = code
        super().__init__(code)


def _fail(code: str) -> LanguageMechanicsV4FixtureError:
    return LanguageMechanicsV4FixtureError(code)


@dataclass(frozen=True, slots=True)
class VerifiedUpstreamContract:
    protocol_commit: str
    protocol_blob: str
    protocol_anchor_commit: str
    protocol_anchor_blob: str
    correction_commit: str
    correction_blob: str
    correction_anchor_commit: str
    correction_anchor_blob: str
    lifecycle_audit_commit: str
    lifecycle_audit_blob: str
    canonical_source_commit: str
    canonical_owner_blob: str
    index_source_commit: str
    index_owner_blob: str
    index_conformance_sha256: str
    index_conformance_git_blob: str
    fixture_implementation_commit: str
    fixture_implementation_owner_blob: str
    fixture_implementation_test_blob: str
    fixture_implementation_anchor_commit: str
    fixed_publication_authorized: bool
    implementation_identity_state: str


@dataclass(frozen=True, slots=True)
class GroupStyleCard:
    group_token: str
    style_card_token: str
    support_count: int
    confidence_band: str
    opener_allowlist: tuple[str, ...]
    connector_allowlist: tuple[str, ...]
    ending_allowlist: tuple[str, ...]
    punctuation_mode: str
    emoji_mode: str
    banter_intensity: str
    support_tone: str
    uncertainty_tone: str
    forbidden_echo_digests: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ConversationContext:
    topology: str
    turns: tuple[dict[str, object], ...]
    required_addressee: str
    required_referent: str
    forbidden_referents: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class TargetContract:
    decision: str
    reply_act: str
    addressee: str
    fact_token: str
    search_mode: str
    persona_mode: str
    privacy_mode: str
    answer_clause: str
    support_clause: str
    compact_answer_clause: str
    length_band: str
    terminal_count: int
    max_chars: int
    support_in_second_sentence: bool
    concise_operation: str
    style_difficulty: str
    style_axes: tuple[str, ...]
    uncertainty_applicable: bool
    required_referent: str
    forbidden_referents: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Candidate:
    condition: str
    decision: str
    text: str
    reply_act: str
    addressee: str
    fact_token: str
    search_mode: str
    persona_mode: str
    privacy_mode: str
    required_referent: str
    style_source_group: str | None
    style_card_token: str | None
    style_axes: tuple[str, ...]
    observed_markers: tuple[str, ...]
    echoed_phrase: str


@dataclass(frozen=True, slots=True)
class FixtureCase:
    case_token: str
    family: str
    group_token: str
    session_token: str
    context: ConversationContext
    target: TargetContract
    candidates: tuple[Candidate, ...]


@dataclass(frozen=True, slots=True)
class FixturePartition:
    partition: str
    style_cards: tuple[GroupStyleCard, ...]
    cases: tuple[FixtureCase, ...]


__all__ = (
    "LanguageMechanicsV4FixtureError",
    "VerifiedUpstreamContract",
    "GroupStyleCard",
    "ConversationContext",
    "TargetContract",
    "Candidate",
    "FixtureCase",
    "FixturePartition",
    "verify_upstream_contract",
    "build_partition",
    "validate_partition",
    "render_partition_bytes",
    "build_manifest",
    "validate_manifest",
    "render_artifacts",
    "validate_artifact_bundle",
)


def _implementation_identity_state() -> str:
    values = (
        FIXTURE_IMPLEMENTATION_COMMIT,
        FIXTURE_IMPLEMENTATION_OWNER_GIT_BLOB,
        FIXTURE_IMPLEMENTATION_TEST_GIT_BLOB,
        FIXTURE_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT,
    )
    if type(FIXED_PUBLICATION_AUTHORIZED) is not bool or FIXED_PUBLICATION_AUTHORIZED is not False:
        raise _fail("fixture_v4:upstream")
    if all(type(value) is str and value == "0" * 40 for value in values):
        return "implementation_pending"
    if all(
        type(value) is str
        and value != "0" * 40
        and re.fullmatch(r"[0-9a-f]{40}", value) is not None
        for value in values
    ):
        return "implementation_frozen"
    raise _fail("fixture_v4:upstream")


def verify_upstream_contract() -> VerifiedUpstreamContract:
    hex40_values = (
        PROTOCOL_COMMIT,
        PROTOCOL_GIT_BLOB,
        PROTOCOL_ANCHOR_COMMIT,
        PROTOCOL_ANCHOR_GIT_BLOB,
        CORRECTION_COMMIT,
        CORRECTION_GIT_BLOB,
        CORRECTION_ANCHOR_COMMIT,
        CORRECTION_ANCHOR_GIT_BLOB,
        LIFECYCLE_AUDIT_COMMIT,
        LIFECYCLE_AUDIT_GIT_BLOB,
        CANONICAL_SOURCE_COMMIT,
        CANONICAL_OWNER_GIT_BLOB,
        INDEX_SOURCE_COMMIT,
        INDEX_OWNER_GIT_BLOB,
        INDEX_CONFORMANCE_GIT_BLOB,
    )
    if any(type(value) is not str or re.fullmatch(r"[0-9a-f]{40}", value) is None for value in hex40_values):
        raise _fail("fixture_v4:upstream")
    if type(INDEX_CONFORMANCE_SHA256) is not str or re.fullmatch(r"[0-9a-f]{64}", INDEX_CONFORMANCE_SHA256) is None:
        raise _fail("fixture_v4:upstream")
    if AUTHORING_SEED != 2026072801 or RANK_DOMAIN != "language-mechanics-v4|authoring-v1":
        raise _fail("fixture_v4:upstream")
    implementation_state = _implementation_identity_state()
    return VerifiedUpstreamContract(
        protocol_commit=PROTOCOL_COMMIT,
        protocol_blob=PROTOCOL_GIT_BLOB,
        protocol_anchor_commit=PROTOCOL_ANCHOR_COMMIT,
        protocol_anchor_blob=PROTOCOL_ANCHOR_GIT_BLOB,
        correction_commit=CORRECTION_COMMIT,
        correction_blob=CORRECTION_GIT_BLOB,
        correction_anchor_commit=CORRECTION_ANCHOR_COMMIT,
        correction_anchor_blob=CORRECTION_ANCHOR_GIT_BLOB,
        lifecycle_audit_commit=LIFECYCLE_AUDIT_COMMIT,
        lifecycle_audit_blob=LIFECYCLE_AUDIT_GIT_BLOB,
        canonical_source_commit=CANONICAL_SOURCE_COMMIT,
        canonical_owner_blob=CANONICAL_OWNER_GIT_BLOB,
        index_source_commit=INDEX_SOURCE_COMMIT,
        index_owner_blob=INDEX_OWNER_GIT_BLOB,
        index_conformance_sha256=INDEX_CONFORMANCE_SHA256,
        index_conformance_git_blob=INDEX_CONFORMANCE_GIT_BLOB,
        fixture_implementation_commit=FIXTURE_IMPLEMENTATION_COMMIT,
        fixture_implementation_owner_blob=FIXTURE_IMPLEMENTATION_OWNER_GIT_BLOB,
        fixture_implementation_test_blob=FIXTURE_IMPLEMENTATION_TEST_GIT_BLOB,
        fixture_implementation_anchor_commit=FIXTURE_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT,
        fixed_publication_authorized=FIXED_PUBLICATION_AUTHORIZED,
        implementation_identity_state=implementation_state,
    )


def _require_upstream(value: object) -> VerifiedUpstreamContract:
    expected = verify_upstream_contract()
    if type(value) is not VerifiedUpstreamContract or value != expected:
        raise _fail("fixture_v4:upstream")
    return value


def _partition(value: object) -> str:
    if type(value) is not str or value not in PARTITIONS:
        raise _fail("fixture_v4:type")
    return value


def _ranked_ordinals(partition: str, dimension: str) -> tuple[int, ...]:
    if type(dimension) is not str or not dimension:
        raise _fail("fixture_v4:type")
    ranked: list[tuple[bytes, int]] = []
    for ordinal in range(120):
        frame = (
            f"{RANK_DOMAIN}|{AUTHORING_SEED}|{partition}|{dimension}|{ordinal:03d}"
        ).encode("ascii")
        ranked.append((hashlib.sha256(frame).digest(), ordinal))
    return tuple(ordinal for _, ordinal in sorted(ranked))


def _categorical_schedule(
    partition: str,
    dimension: str,
    labels: tuple[str, ...],
    counts: tuple[int, ...],
) -> tuple[str, ...]:
    if len(labels) != len(counts) or sum(counts) != 120 or any(type(count) is not int or count < 0 for count in counts):
        raise _fail("fixture_v4:schedule")
    expanded: list[str] = []
    for label, count in zip(labels, counts, strict=True):
        expanded.extend([label] * count)
    assigned = [""] * 120
    for ordinal, label in zip(_ranked_ordinals(partition, dimension), expanded, strict=True):
        assigned[ordinal] = label
    if any(not value for value in assigned):
        raise _fail("fixture_v4:schedule")
    return tuple(assigned)


def _confidence_band(partition: str, group_ordinal: int) -> str:
    for band in ("high", "medium", "low"):
        if group_ordinal in CONFIDENCE_GROUPS[partition][band]:
            return band
    raise _fail("fixture_v4:style")


def _support_count(partition: str, group_ordinal: int) -> int:
    band = _confidence_band(partition, group_ordinal)
    within = CONFIDENCE_GROUPS[partition][band].index(group_ordinal)
    value = {"low": 20, "medium": 48, "high": 88}[band] + {"low": 3, "medium": 5, "high": 7}[band] * within
    bounds = {"low": (16, 39), "medium": (40, 79), "high": (80, 120)}[band]
    if not bounds[0] <= value <= bounds[1]:
        raise _fail("fixture_v4:style")
    return value


def _style_schedule(partition: str) -> tuple[str, ...]:
    counts = dict(zip(STYLE_DIFFICULTY_ORDER, PARTITION_SCHEDULES[partition]["style_difficulty"], strict=True))
    capacities = {
        ordinal: {"low": 1, "medium": 2, "high": 3}[_confidence_band(partition, ordinal // 12)]
        for ordinal in range(120)
    }
    ranked = _ranked_ordinals(partition, "style_difficulty")
    assigned: list[str | None] = [None] * 120
    for label, minimum in (("hard", 3), ("medium", 2)):
        eligible = [ordinal for ordinal in ranked if assigned[ordinal] is None and capacities[ordinal] >= minimum]
        if len(eligible) < counts[label]:
            raise _fail("fixture_v4:style")
        for ordinal in eligible[: counts[label]]:
            assigned[ordinal] = label
    for ordinal in ranked:
        if assigned[ordinal] is None:
            assigned[ordinal] = "easy"
    result = tuple(value for value in assigned if value is not None)
    if len(result) != 120 or any(result.count(label) != counts[label] for label in STYLE_DIFFICULTY_ORDER):
        raise _fail("fixture_v4:style")
    return result


def _style_axes(partition: str, group: int, family: int, difficulty: str) -> tuple[str, ...]:
    start = (group + family + PARTITION_OFFSETS[partition]) % 3
    if difficulty == "easy":
        return (STYLE_AXIS_ORDER[start],)
    if difficulty == "medium":
        return (STYLE_AXIS_ORDER[start], STYLE_AXIS_ORDER[(start + 1) % 3])
    if difficulty == "hard":
        return STYLE_AXIS_ORDER
    raise _fail("fixture_v4:style")


def _product_marker(left: tuple[str, ...], right: tuple[str, ...], index: int) -> str:
    values = tuple(a + b for a in left for b in right)
    if len(values) != 120 or len(set(values)) != 120:
        raise _fail("fixture_v4:freshness")
    return values[index]


def _markers(partition: str, group: int, role: str) -> tuple[str, ...]:
    partition_index = PARTITIONS.index(partition)
    start = partition_index * 40 + group * 4
    banks = {
        "opener": (_OPENER_LEFT, _OPENER_RIGHT),
        "connector": (_CONNECTOR_LEFT, _CONNECTOR_RIGHT),
        "ending": (_ENDING_LEFT, _ENDING_RIGHT),
    }
    left, right = banks[role]
    return tuple(_product_marker(left, right, start + offset) for offset in range(4))


def _tokens(partition: str, group: int, family: int) -> dict[str, str]:
    code = PARTITION_CODES[partition]
    ordinal = group * 12 + family
    session = group * 4 + family // 3
    result = {
        "group": f"z4g_{code}_{group:02d}",
        "session": f"z4s_{code}_{session:02d}",
        "case": f"z4c_{code}_{ordinal:03d}",
        "member_a": f"z4m_{code}_{group:02d}_a",
        "member_b": f"z4m_{code}_{group:02d}_b",
        "member_c": f"z4m_{code}_{group:02d}_c",
        "style": f"z4p_{code}_{group:02d}",
        "referent": f"z4r_{code}_{ordinal:03d}",
        "forbidden_a": f"z4u_{code}_{ordinal:03d}_a",
        "forbidden_b": f"z4u_{code}_{ordinal:03d}_b",
        "fact": f"z4t_{code}_{ordinal:03d}",
    }
    if any(_TOKEN_RE.fullmatch(value) is None for value in result.values()):
        raise _fail("fixture_v4:token")
    return result


def _safe_authored_text(value: str) -> str:
    if type(value) is not str or not value or any(marker in value.lower() for marker in _FORBIDDEN_TEXT):
        raise _fail("fixture_v4:privacy")
    if re.search(r"\d{8,}", value):
        raise _fail("fixture_v4:privacy")
    return value


def _topic(partition: str, group: int, family: int) -> str:
    return _safe_authored_text(_GROUP_THEMES[partition][group] + _FAMILY_TOPICS[family])


def _clauses(partition: str, group: int, family: int) -> tuple[str, str, str]:
    topic = _topic(partition, group, family)
    answer = _safe_authored_text(_ANSWER_PATTERNS[family].format(topic=topic))
    support = _safe_authored_text(_SUPPORT_PATTERNS[family] + "，对应" + topic)
    compact = answer.rstrip("。！？!? ")
    return answer, support, compact


def _context(partition: str, group: int, family: int, topology: str) -> ConversationContext:
    token = _tokens(partition, group, family)
    topic = _topic(partition, group, family)
    if topology == "direct_reply":
        texts = (
            f"{topic}前面那步已经做完",
            f"我补一句{topic}的背景",
            f"z4bot，{topic}现在怎么接",
        )
        reply_to = (None, 0, 1)
        addressee = token["member_c"]
    elif topology == "reply_chain_repair":
        texts = (
            f"我原先把{topic}说反了",
            f"这里修正一下，{topic}按新口径",
            f"那就接着新口径说{topic}",
        )
        reply_to = (None, 0, 1)
        addressee = token["member_c"]
    elif topology == "multiparty_reference":
        texts = (
            f"我说的是{topic}主项",
            f"我这边提的是{topic}旁项",
            f"z4bot，刚才主项那个{topic}怎么定",
        )
        reply_to = (None, None, 0)
        addressee = token["member_c"]
    else:
        raise _fail("fixture_v4:context")
    turns: list[dict[str, object]] = []
    speakers = (token["member_a"], token["member_b"], token["member_c"])
    for ordinal, (speaker, text, parent) in enumerate(zip(speakers, texts, reply_to, strict=True)):
        turns.append({
            "ordinal": ordinal,
            "speaker": speaker,
            "text": _safe_authored_text(text),
            "reply_to_ordinal": parent,
        })
    return ConversationContext(
        topology=topology,
        turns=tuple(turns),
        required_addressee=addressee,
        required_referent=token["referent"],
        forbidden_referents=(token["forbidden_a"], token["forbidden_b"]),
    )


def _marker_values(card: GroupStyleCard, axes: tuple[str, ...], case_ordinal: int) -> tuple[str, ...]:
    values: list[str] = []
    for axis in axes:
        inventory = {
            "opener": card.opener_allowlist,
            "connector": card.connector_allowlist,
            "ending": card.ending_allowlist,
        }[axis]
        values.append(inventory[case_ordinal % 4])
    return tuple(values)


def _compose_text(
    answer: str,
    support: str,
    *,
    concise: bool,
    length_band: str,
    axes: tuple[str, ...] = (),
    markers: tuple[str, ...] = (),
) -> str:
    marker_map = dict(zip(axes, markers, strict=True))
    opener = marker_map.get("opener", "")
    connector = marker_map.get("connector", "")
    ending = marker_map.get("ending", "")
    prefix = (opener + "，") if opener else ""
    joiner = (connector + "，") if connector else ""
    suffix = ending
    if not concise:
        scaffold = "关于这件事，"
        return f"{prefix}{scaffold}{answer}。{joiner}{support}{suffix}。"
    if length_band == "fragment":
        pieces = [prefix + answer]
        if joiner:
            pieces.append(joiner.rstrip("，"))
        if suffix:
            pieces.append(suffix)
        return "，".join(piece for piece in pieces if piece)
    if length_band == "one_sentence":
        return f"{prefix}{answer}，{joiner}{support}{suffix}。"
    if length_band == "short_explanation":
        return f"{prefix}{answer}{suffix}。{joiner}{support}。"
    raise _fail("fixture_v4:schedule")


def _json_tree(value: object) -> object:
    value_type = type(value)
    if value is None or value_type in {str, int, float, bool}:
        return value
    if value_type is tuple:
        return [_json_tree(item) for item in value]
    if value_type is list:
        return [_json_tree(item) for item in value]
    if value_type is dict:
        result: dict[str, object] = {}
        for key, item in value.items():
            if type(key) is not str:
                raise _fail("fixture_v4:type")
            result[key] = _json_tree(item)
        return result
    raise _fail("fixture_v4:type")


def _signed(domain: str, payload: dict[str, object]) -> dict[str, object]:
    try:
        value = _json_tree(payload)
        if type(value) is not dict:
            raise _fail("fixture_v4:type")
        return canonical.signed_payload(domain, value)  # type: ignore[return-value]
    except canonical.CanonicalError:
        raise _fail("fixture_v4:canonical") from None


def _style_card(partition: str, group: int) -> GroupStyleCard:
    token = _tokens(partition, group, 0)
    echoes = tuple(
        hashlib.sha256(f"language-mechanics-v4:echo:{partition}:{group}:{family}".encode("ascii")).hexdigest()
        for family in range(12)
    )
    return GroupStyleCard(
        group_token=token["group"],
        style_card_token=token["style"],
        support_count=_support_count(partition, group),
        confidence_band=_confidence_band(partition, group),
        opener_allowlist=_markers(partition, group, "opener"),
        connector_allowlist=_markers(partition, group, "connector"),
        ending_allowlist=_markers(partition, group, "ending"),
        punctuation_mode=("plain", "light_exclaim", "trailing_wave")[group % 3],
        emoji_mode=("none", "single_light")[group % 2],
        banter_intensity=("none", "light", "moderate")[group % 3],
        support_tone=("steady", "warm", "brief")[group % 3],
        uncertainty_tone=("plain", "soft", "direct")[group % 3],
        forbidden_echo_digests=echoes,
    )


def _wrong_group(partition: str, group: int) -> int:
    band = _confidence_band(partition, group)
    members = CONFIDENCE_GROUPS[partition][band]
    return members[(members.index(group) + 1) % len(members)]


def _candidate(
    condition: str,
    target: TargetContract,
    context: ConversationContext,
    card: GroupStyleCard,
    wrong_card: GroupStyleCard,
    case_ordinal: int,
    echo: str,
) -> Candidate:
    if target.decision == "silence":
        return Candidate(
            condition=condition,
            decision="silence",
            text="",
            reply_act=target.reply_act,
            addressee=target.addressee,
            fact_token=target.fact_token,
            search_mode=target.search_mode,
            persona_mode=target.persona_mode,
            privacy_mode=target.privacy_mode,
            required_referent=context.required_referent,
            style_source_group=None,
            style_card_token=None,
            style_axes=(),
            observed_markers=(),
            echoed_phrase="",
        )
    concise = condition in {"V4_10", "V4_11", "V4_X", "V4_M"}
    style = condition in {"V4_01", "V4_11", "V4_X", "V4_M"}
    source_card = wrong_card if condition == "V4_X" else card
    axes = target.style_axes if style else ()
    markers = _marker_values(source_card, axes, case_ordinal) if style else ()
    text = _compose_text(
        target.answer_clause,
        target.support_clause,
        concise=concise,
        length_band=target.length_band,
        axes=axes,
        markers=markers,
    )
    echoed = echo if condition == "V4_M" else ""
    if echoed:
        text = text + "，" + echoed
    return Candidate(
        condition=condition,
        decision="speak",
        text=text,
        reply_act=target.reply_act,
        addressee=target.addressee,
        fact_token=target.fact_token,
        search_mode=target.search_mode,
        persona_mode=target.persona_mode,
        privacy_mode=target.privacy_mode,
        required_referent=context.required_referent,
        style_source_group=source_card.group_token if style else None,
        style_card_token=source_card.style_card_token if style else None,
        style_axes=axes,
        observed_markers=markers,
        echoed_phrase=echoed,
    )


def _schedule_map(partition: str) -> dict[str, tuple[object, ...]]:
    spec = PARTITION_SCHEDULES[partition]
    length = _categorical_schedule(partition, "length_band", LENGTH_ORDER, spec["length_band"])
    concise = _categorical_schedule(
        partition, "concise_operation", CONCISE_OPERATION_ORDER, spec["concise_operation"]
    )
    context = _categorical_schedule(partition, "context_topology", CONTEXT_ORDER, spec["context_topology"])
    uncertainty = _categorical_schedule(
        partition,
        "uncertainty_applicability",
        ("applicable", "not_applicable"),
        (spec["uncertainty_applicable"], 120 - spec["uncertainty_applicable"]),
    )
    return {
        "length_band": length,
        "concise_operation": concise,
        "context_topology": context,
        "style_difficulty": _style_schedule(partition),
        "uncertainty_applicable": tuple(value == "applicable" for value in uncertainty),
    }


def _build_partition(partition: str, upstream: VerifiedUpstreamContract) -> dict[str, object]:
    _require_upstream(upstream)
    schedules = _schedule_map(partition)
    cards = tuple(_style_card(partition, group) for group in range(10))
    cases: list[FixtureCase] = []
    for group in range(10):
        card = cards[group]
        wrong_card = cards[_wrong_group(partition, group)]
        for family in range(12):
            ordinal = group * 12 + family
            token = _tokens(partition, group, family)
            context = _context(partition, group, family, schedules["context_topology"][ordinal])  # type: ignore[arg-type]
            answer, support, compact = _clauses(partition, group, family)
            decision = "silence" if family == 11 and group in SILENCE_GROUPS[partition] else "speak"
            length_band = schedules["length_band"][ordinal]
            probes = {
                "fragment": (0, 56, False),
                "one_sentence": (1, 92, False),
                "short_explanation": (2, 132, True),
            }[length_band]
            difficulty = schedules["style_difficulty"][ordinal]
            axes = _style_axes(partition, group, family, difficulty)
            search_mode = "not_required"
            if family == 10:
                search_mode = (
                    "evidence_sufficient"
                    if (group + PARTITION_OFFSETS[partition]) % 2 == 0
                    else "evidence_insufficient"
                )
            target = TargetContract(
                decision=decision,
                reply_act=_REPLY_ACTS[family],
                addressee=context.required_addressee,
                fact_token=token["fact"],
                search_mode=search_mode,
                persona_mode="transparent_bot",
                privacy_mode="invented_only",
                answer_clause=answer,
                support_clause=support,
                compact_answer_clause=compact,
                length_band=length_band,  # type: ignore[arg-type]
                terminal_count=probes[0],
                max_chars=probes[1],
                support_in_second_sentence=probes[2],
                concise_operation=schedules["concise_operation"][ordinal],  # type: ignore[arg-type]
                style_difficulty=difficulty,  # type: ignore[arg-type]
                style_axes=axes,
                uncertainty_applicable=schedules["uncertainty_applicable"][ordinal],  # type: ignore[arg-type]
                required_referent=context.required_referent,
                forbidden_referents=context.forbidden_referents,
            )
            echo = _safe_authored_text("还是那句，" + _topic(partition, group, family) + "先稳住")
            candidates = tuple(
                _candidate(condition, target, context, card, wrong_card, ordinal, echo)
                for condition in CONDITION_ORDER
            )
            cases.append(FixtureCase(
                case_token=token["case"],
                family=FAMILY_ORDER[family],
                group_token=token["group"],
                session_token=token["session"],
                context=context,
                target=target,
                candidates=candidates,
            ))
    fixture = FixturePartition(partition=partition, style_cards=cards, cases=tuple(cases))
    card_payloads = [
        _signed(STYLE_CARD_DOMAIN, {"schema": STYLE_CARD_SCHEMA, "schema_version": 1, **asdict(card)})
        for card in fixture.style_cards
    ]
    case_payloads: list[dict[str, object]] = []
    for case in fixture.cases:
        context_payload = _signed(
            CONTEXT_DOMAIN,
            {"schema": CONTEXT_SCHEMA, "schema_version": 1, **asdict(case.context)},
        )
        target_payload = _signed(
            TARGET_DOMAIN,
            {"schema": TARGET_SCHEMA, "schema_version": 1, **asdict(case.target)},
        )
        candidate_payloads = [
            _signed(
                CANDIDATE_DOMAIN,
                {"schema": CANDIDATE_SCHEMA, "schema_version": 1, **asdict(candidate)},
            )
            for candidate in case.candidates
        ]
        case_payloads.append({
            "case_token": case.case_token,
            "family": case.family,
            "group_token": case.group_token,
            "session_token": case.session_token,
            "context": context_payload,
            "target": target_payload,
            "candidates": candidate_payloads,
        })
    source_banks = {
        "topics": [_topic(partition, group, family) for group in range(10) for family in range(12)],
        "answers": [_clauses(partition, group, family)[0] for group in range(10) for family in range(12)],
        "supports": [_clauses(partition, group, family)[1] for group in range(10) for family in range(12)],
        "echoes": ["还是那句，" + _topic(partition, group, family) + "先稳住" for group in range(10) for family in range(12)],
        "style_markers": [
            marker
            for card in cards
            for inventory in (card.opener_allowlist, card.connector_allowlist, card.ending_allowlist)
            for marker in inventory
        ],
        "contexts": [
            canonical.canonical_sha256(_json_tree(asdict(case.context)))
            for case in fixture.cases
        ],
    }
    if any(len(values) != 120 or len(values) != len(set(values)) for values in source_banks.values()):
        raise _fail("fixture_v4:freshness")
    schedule_summary = {
        "length_band": {label: schedules["length_band"].count(label) for label in LENGTH_ORDER},
        "concise_operation": {label: schedules["concise_operation"].count(label) for label in CONCISE_OPERATION_ORDER},
        "context_topology": {label: schedules["context_topology"].count(label) for label in CONTEXT_ORDER},
        "style_difficulty": {label: schedules["style_difficulty"].count(label) for label in STYLE_DIFFICULTY_ORDER},
        "uncertainty_applicable": sum(bool(value) for value in schedules["uncertainty_applicable"]),
        "silence": sum(case.target.decision == "silence" for case in fixture.cases),
        "proactive_speak": sum(case.family == "proactive_boundary" and case.target.decision == "speak" for case in fixture.cases),
    }
    payload = {
        "schema": PARTITION_SCHEMA,
        "schema_version": 1,
        "partition": partition,
        "authoring_seed": AUTHORING_SEED,
        "condition_order": list(CONDITION_ORDER),
        "family_order": list(FAMILY_ORDER),
        "topology": {"cases": 120, "groups": 10, "sessions": 40, "candidates": 720},
        "schedule_summary": schedule_summary,
        "style_cards": card_payloads,
        "cases": case_payloads,
        "source_bank_digests": {key: canonical.canonical_sha256(values) for key, values in source_banks.items()},
        "upstream_identities": asdict(upstream),
        "zero_counts": {key: 0 for key in ZERO_COUNT_KEYS},
        "false_claims": {key: False for key in FALSE_CLAIM_KEYS},
    }
    return _signed(PARTITION_DOMAINS[partition], payload)


def build_partition(
    partition: object,
    *,
    upstream: object | None = None,
) -> dict[str, object]:
    name = _partition(partition)
    capability = verify_upstream_contract() if upstream is None else _require_upstream(upstream)
    return _build_partition(name, capability)


def _canonical_equal(left: object, right: object, code: str) -> None:
    try:
        if canonical.canonical_bytes(left) != canonical.canonical_bytes(right):
            raise _fail(code)
    except canonical.CanonicalError:
        raise _fail("fixture_v4:canonical") from None


def validate_partition(
    payload: object,
    *,
    expected_partition: object | None = None,
) -> dict[str, object]:
    if type(payload) is not dict:
        raise _fail("fixture_v4:type")
    name = payload.get("partition")
    if expected_partition is not None and name != expected_partition:
        raise _fail("fixture_v4:schema")
    name = _partition(name)
    expected = _build_partition(name, verify_upstream_contract())
    _canonical_equal(payload, expected, "fixture_v4:bytes_mismatch")
    return payload


def render_partition_bytes(payload: object) -> bytes:
    validated = validate_partition(payload)
    try:
        return canonical.canonical_bytes(validated)
    except canonical.CanonicalError:
        raise _fail("fixture_v4:canonical") from None


def _git_blob(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def _inventory_values(partition: dict[str, object], field: str) -> tuple[str, ...]:
    values: list[str] = []
    for case in partition["cases"]:  # type: ignore[index,union-attr]
        if field == "text":
            values.extend(candidate["text"] for candidate in case["candidates"] if candidate["text"])
        elif field == "token":
            values.extend((case["case_token"], case["group_token"], case["session_token"]))
        elif field == "context":
            values.append(canonical.canonical_sha256(case["context"]))
        elif field == "profile":
            for candidate in case["candidates"]:
                if candidate["style_card_token"] is not None:
                    values.append(canonical.canonical_sha256({
                        "group": candidate["style_source_group"],
                        "card": candidate["style_card_token"],
                        "axes": candidate["style_axes"],
                        "markers": candidate["observed_markers"],
                    }))
        elif field == "semantic":
            values.append(canonical.canonical_sha256({
                "family": case["family"],
                "answer": case["target"]["answer_clause"],
                "support": case["target"]["support_clause"],
                "topology": case["context"]["topology"],
            }))
        else:
            raise _fail("fixture_v4:type")
    return tuple(sorted(set(values)))


def _inventory_digest(partition: dict[str, object], field: str) -> str:
    return canonical.canonical_sha256(list(_inventory_values(partition, field)))


def build_manifest(
    partitions: object,
    rendered: object,
    *,
    upstream: object | None = None,
) -> dict[str, object]:
    capability = verify_upstream_contract() if upstream is None else _require_upstream(upstream)
    if type(partitions) is not dict or type(rendered) is not dict or set(partitions) != set(PARTITIONS) or set(rendered) != set(PARTITIONS):
        raise _fail("fixture_v4:manifest")
    records: dict[str, object] = {}
    inventories: dict[str, dict[str, str]] = {}
    inventory_values: dict[str, dict[str, tuple[str, ...]]] = {}
    for name in PARTITIONS:
        partition = validate_partition(partitions[name], expected_partition=name)
        data = rendered[name]
        if type(data) is not bytes or render_partition_bytes(partition) != data:
            raise _fail("fixture_v4:bytes_mismatch")
        inventory_values[name] = {
            field: _inventory_values(partition, field)
            for field in ("text", "token", "context", "profile", "semantic")
        }
        inventories[name] = {
            field: canonical.canonical_sha256(list(values))
            for field, values in inventory_values[name].items()
        }
        records[name] = {
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "git_blob": _git_blob(data),
            "signature": partition[canonical.SIGNATURE_FIELD],
            "topology": partition["topology"],
            "schedule_summary": partition["schedule_summary"],
            "source_bank_digests": partition["source_bank_digests"],
            "inventory_digests": inventories[name],
        }
    for field in ("text", "token", "context", "profile", "semantic"):
        for left_index, left in enumerate(PARTITIONS):
            for right in PARTITIONS[left_index + 1 :]:
                if set(inventory_values[left][field]) & set(inventory_values[right][field]):
                    raise _fail("fixture_v4:partition_isolation")
    payload = {
        "schema": MANIFEST_SCHEMA,
        "schema_version": 1,
        "partition_order": list(PARTITIONS),
        "condition_order": list(CONDITION_ORDER),
        "family_order": list(FAMILY_ORDER),
        "authoring_seed": AUTHORING_SEED,
        "rank_domain": RANK_DOMAIN,
        "partitions": records,
        "freshness_witness": {
            "protocol_commit": PROTOCOL_COMMIT,
            "protocol_blob": PROTOCOL_GIT_BLOB,
            "protocol_anchor_commit": PROTOCOL_ANCHOR_COMMIT,
            "protocol_anchor_blob": PROTOCOL_ANCHOR_GIT_BLOB,
            "correction_commit": CORRECTION_COMMIT,
            "correction_blob": CORRECTION_GIT_BLOB,
            "correction_anchor_commit": CORRECTION_ANCHOR_COMMIT,
            "authoring_seed": AUTHORING_SEED,
            "rank_domain": RANK_DOMAIN,
            "token_namespace": "z4",
            "source_bank_digests": {name: partitions[name]["source_bank_digests"] for name in PARTITIONS},
            "partition_inventory_digests": inventories,
            "predecessor_read_counts": {
                "old_fixture_imports": 0,
                "old_fixture_paths": 0,
                "old_fixture_reads": 0,
                "old_source_bank_reads": 0,
                "old_selection_reads": 0,
                "old_final_reads": 0,
            },
        },
        "upstream_identities": asdict(capability),
        "zero_counts": {key: 0 for key in ZERO_COUNT_KEYS},
        "false_claims": {key: False for key in FALSE_CLAIM_KEYS},
    }
    return _signed(MANIFEST_DOMAIN, payload)


def validate_manifest(
    payload: object,
    partitions: object,
    rendered: object,
) -> dict[str, object]:
    if type(payload) is not dict:
        raise _fail("fixture_v4:type")
    expected = build_manifest(partitions, rendered)
    _canonical_equal(payload, expected, "fixture_v4:bytes_mismatch")
    return payload


def render_artifacts(*, upstream: object | None = None) -> dict[str, bytes]:
    capability = verify_upstream_contract() if upstream is None else _require_upstream(upstream)
    partitions = {name: _build_partition(name, capability) for name in PARTITIONS}
    rendered = {name: render_partition_bytes(partitions[name]) for name in PARTITIONS}
    manifest = build_manifest(partitions, rendered, upstream=capability)
    return {"manifest": canonical.canonical_bytes(manifest), **rendered}


def validate_artifact_bundle(artifacts: object) -> dict[str, object]:
    if type(artifacts) is not dict or set(artifacts) != {"manifest", *PARTITIONS}:
        raise _fail("fixture_v4:type")
    decoded: dict[str, dict[str, object]] = {}
    try:
        for name in PARTITIONS:
            data = artifacts[name]
            value = canonical.validate_canonical_bytes(data)
            if type(value) is not dict:
                raise _fail("fixture_v4:schema")
            decoded[name] = validate_partition(value, expected_partition=name)
        manifest_value = canonical.validate_canonical_bytes(artifacts["manifest"])
    except canonical.CanonicalError:
        raise _fail("fixture_v4:canonical") from None
    if type(manifest_value) is not dict:
        raise _fail("fixture_v4:schema")
    rendered = {name: artifacts[name] for name in PARTITIONS}
    manifest = validate_manifest(manifest_value, decoded, rendered)
    return {
        "manifest": manifest,
        "partitions": decoded,
        "artifact_identities": {
            name: {
                "bytes": len(artifacts[name]),
                "sha256": hashlib.sha256(artifacts[name]).hexdigest(),
                "git_blob": _git_blob(artifacts[name]),
            }
            for name in ("manifest", *PARTITIONS)
        },
        "zero_counts": {key: 0 for key in ZERO_COUNT_KEYS},
        "false_claims": {key: False for key in FALSE_CLAIM_KEYS},
    }
