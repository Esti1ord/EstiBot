"""Aggregate-only feature extraction for sanitized group messages."""
from __future__ import annotations

import re

from .contracts import (
    APPROVED_ADDRESS_TOKENS,
    APPROVED_DISCOURSE_TOKENS,
    FeatureObservation,
    StyleLearningPolicy,
    UserPreferenceObservation,
    is_safe_user_nickname,
)


_CQ_RE = re.compile(r"\[CQ:[^\]]*\]", re.IGNORECASE)
_URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_RAW_ID_RE = re.compile(r"(?<!\d)\d{6,}(?!\d)")
_SEPARATED_ID_RE = re.compile(r"(?<!\d)(?:\d[\s._-]?){6,}(?!\d)")
_EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
_IP_RE = re.compile(r"(?<!\d)(?:\d{1,3}\.){3}\d{1,3}(?!\d)")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_CJK_RE = re.compile(r"[\u3400-\u9fff]")
_ASCII_WORD_RE = re.compile(r"[A-Za-z]{2,}")
_EMOJI_RE = re.compile(r"[😂🤣😭😅🥺😆😁🙂🙃😋🤔😮😱👍👏🎉❤♥]")
_LAUGHTER_RE = re.compile(r"(?:哈){2,}|(?:嘿){2,}|(?:笑死|哈哈|hhh+|lol)", re.IGNORECASE)
_SENTENCE_RE = re.compile(r"[。！？!?~～]+")
_ASCII_TECH_RE = re.compile(r"\b(?:api|sql|http|json|python|java|linux|bug|commit|cpu|gpu)\b", re.IGNORECASE)
_CJK_TECH_RE = re.compile(r"(?:模型|接口|参数|代码|版本|日志|数据库|事务|并发|回滚|调度)")
_CODE_TECH_RE = re.compile(r"`[^`]+`")

_SECRET_MARKERS = (
    "authorization", "bearer ", "api key", "api_key", "apikey", "token",
    "secret", "password", "passwd", "cookie", "密钥", "令牌", "密码",
)
_PRIVATE_MARKERS = (
    "身份证", "银行卡", "手机号", "家庭住址", "住址", "病历", "诊断结果",
    "工资", "欠款", "性取向", "私聊记录", "聊天记录截图",
)
_USER_PROFILE_SENSITIVE_MARKERS = (
    "政治立场", "政治观点", "党员", "选举", "宗教信仰", "信教",
    "抑郁症", "焦虑症", "精神疾病", "病史", "残疾", "过敏史",
    "同性恋", "异性恋", "双性恋", "性别认同", "性经历",
    "存款", "负债", "资产", "收入", "征信", "借款",
    "婚姻状况", "男朋友", "女朋友", "前任", "家庭关系",
    "智商", "能力差", "没能力", "性格", "人格", "心理画像",
)
_HARASSMENT_MARKERS = (
    "去死", "杀了你", "弄死你", "人肉", "开盒", "废物", "畜生", "贱人",
    "傻逼", "妈的", "滚你妈",
)
_FORMAL_MARKERS = ("请问", "麻烦", "劳烦", "感谢", "您好", "是否可以", "能否")
_SOFT_MARKERS = ("可能", "也许", "要不", "可以的话", "感觉", "我觉得", "方便吗")
_DIRECT_MARKERS = ("直接", "赶紧", "快点", "别", "就", "给我")
_HUMOR_MARKERS = ("笑死", "好家伙", "难绷", "离谱", "蚌埠住", "抽象", "整活")
_TEASING_MARKERS = ("你小子", "又来", "就这", "可以啊你", "真有你的")
_NICKNAME_RE = re.compile(
    r"(?:^|[，,。！？!?；;\s])"
    r"(?:算了)?(?:请|麻烦)?(?:以后|下次|之后|今后|往后|这次)?"
    r"(?:你)?(?:就|都|还是|可以)?(?:叫我|称呼我)(?:叫)?[\s“”\"'：:]*"
    r"([\u3400-\u9fffA-Za-z·]{1,20})"
)
_THIRD_PARTY_PREFERENCE_MARKERS = (
    "他说", "她说", "他们说", "她们说", "别人说", "有人说",
    "据他", "据她", "转述", "引用", "原话", "消息里", "聊天里",
    "帮他", "帮她", "替他", "替她", "他喜欢", "她喜欢",
    "他想要", "她想要", "他要求", "她要求", "叫他", "叫她", "称呼他", "称呼她",
)
_EXPLICIT_USER_PREFERENCE_RULES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("answer_detail", "fragment", ("几个字就行", "几个字回答", "只回几个字", "越短越好")),
    ("answer_detail", "one_sentence", ("一句话就行", "一句话回答", "简短点", "简短一点", "别展开", "短点说")),
    ("answer_detail", "short_explanation", ("详细点", "详细一点", "展开说", "展开讲", "多解释", "讲清楚点")),
    ("directness", "soft", ("委婉点", "委婉一点", "温柔点", "别太直接", "说柔和点")),
    ("directness", "direct", ("直接点", "直接说", "别绕", "别拐弯", "有话直说")),
    ("mild_teasing", "disabled", ("别调侃我", "不要调侃我", "别开我玩笑", "别损我", "不要损我")),
    ("mild_teasing", "familiar", ("可以调侃我", "可以损我", "随便损我", "跟我开玩笑", "拿我开玩笑没事")),
    ("emoji_density", "none", ("别用表情", "不要表情", "别发表情", "不要发表情")),
    ("emoji_density", "low", ("少用表情", "少发表情")),
    ("emoji_density", "normal", ("可以用表情", "可以发表情", "多点表情")),
    ("code_switching", "rare", ("别夹英文", "不要夹英文", "全中文", "少用英文")),
    ("code_switching", "familiar", ("可以夹英文", "中英混着", "英文术语直接用", "术语用英文")),
)

def extract_style_observation(value: object, *, policy: StyleLearningPolicy | None = None) -> FeatureObservation | None:
    """Return bounded aggregate observations, never a retained message sample."""
    active_policy = policy if type(policy) is StyleLearningPolicy else StyleLearningPolicy()
    if type(value) is not str:
        return None
    if not value or len(value) > active_policy.max_input_chars:
        return None
    if (
        _CONTROL_RE.search(value)
        or _CQ_RE.search(value)
        or _URL_RE.search(value)
        or _RAW_ID_RE.search(value)
        or _SEPARATED_ID_RE.search(value)
        or _EMAIL_RE.search(value)
        or _IP_RE.search(value)
    ):
        return None
    compact = re.sub(r"\s+", " ", value).strip()
    if len(compact) < 2 or compact.startswith("/") or compact.lower() == "jrrp":
        return None
    lowered = compact.lower()
    if any(marker in lowered for marker in _SECRET_MARKERS):
        return None
    if any(marker in compact for marker in _PRIVATE_MARKERS):
        return None
    if any(marker in compact for marker in _HARASSMENT_MARKERS):
        return None

    length = len(compact)
    sentence_count = max(1, len([part for part in _SENTENCE_RE.split(compact) if part.strip()]))
    punctuation_count = sum(1 for char in compact if char in "，。！？!?、；：…~～,.:")
    emoji_count = len(_EMOJI_RE.findall(compact))
    laughter = bool(_LAUGHTER_RE.search(compact))
    cjk_count = len(_CJK_RE.findall(compact))
    ascii_words = _ASCII_WORD_RE.findall(compact)
    technical_count = (
        len(_ASCII_TECH_RE.findall(compact))
        + len(_CJK_TECH_RE.findall(compact))
        + len(_CODE_TECH_RE.findall(compact))
    )

    features = (
        ("message_length", _length_band(length)),
        ("sentence_count", "one" if sentence_count == 1 else "two" if sentence_count == 2 else "multi"),
        ("formality", "formal" if any(marker in compact for marker in _FORMAL_MARKERS) else "casual"),
        ("directness", _directness_band(compact)),
        ("humor", "present" if laughter or any(marker in compact for marker in _HUMOR_MARKERS) else "absent"),
        ("mild_teasing", "present" if any(marker in compact for marker in _TEASING_MARKERS) else "absent"),
        ("emoji_density", _density_band(emoji_count, length, low=0.015, high=0.06)),
        ("laughter", "present" if laughter else "absent"),
        ("punctuation_density", _density_band(punctuation_count, length, low=0.035, high=0.11)),
        ("code_switching", "common" if ascii_words and cjk_count >= 2 else "rare"),
        ("technical_detail", "deep" if technical_count >= 2 else "balanced" if technical_count else "minimal"),
    )
    address = _matched_tokens(compact, APPROVED_ADDRESS_TOKENS)
    discourse = _matched_tokens(compact, APPROVED_DISCOURSE_TOKENS)
    return FeatureObservation(features=features, address_tokens=address, discourse_tokens=discourse)


def extract_user_preference_observation(
    value: object,
    *,
    eligible: bool,
    policy: StyleLearningPolicy | None = None,
    explicit_only: bool = False,
) -> UserPreferenceObservation | None:
    """Extract allowlisted preferences from one direct interaction with Esti.

    The caller must establish direct/reply-to-bot eligibility.  No ordinary
    group message can opt itself into this path, and no outcome feedback is
    inferred here.
    """
    active_policy = policy if type(policy) is StyleLearningPolicy else StyleLearningPolicy()
    if type(eligible) is not bool or not eligible or type(explicit_only) is not bool:
        return None
    compact = _safe_learning_text(value, active_policy)
    if compact is None:
        return None
    # A direct message can still quote or relay somebody else's preference.
    # Reject it instead of attributing third-party wording to this speaker.
    if any(marker in compact for marker in _THIRD_PARTY_PREFERENCE_MARKERS):
        return None

    selected: dict[str, tuple[str, bool, int]] = {}
    for name, preference, markers in _EXPLICIT_USER_PREFERENCE_RULES:
        position = max((compact.rfind(marker) for marker in markers), default=-1)
        current = selected.get(name)
        if position >= 0 and (current is None or position >= current[2]):
            selected[name] = (preference, True, position)

    nickname_matches = tuple(_NICKNAME_RE.finditer(compact))
    nickname_match = nickname_matches[-1] if nickname_matches else None
    if nickname_match:
        nickname = nickname_match.group(1).strip("·")
        for suffix in ("就行", "即可", "好了"):
            if nickname.endswith(suffix) and len(nickname) > len(suffix):
                nickname = nickname[: -len(suffix)]
                break
        if _safe_nickname(nickname, active_policy):
            selected["nickname"] = (nickname, True, nickname_match.start())

    if not explicit_only:
        length = len(compact)
        selected.setdefault(
            "answer_detail",
            ("fragment" if length <= 8 else "one_sentence" if length <= 36 else "short_explanation", False, -1),
        )
        directness = _directness_band(compact)
        selected.setdefault(
            "directness",
            ("soft" if directness == "soft" else "direct" if directness == "blunt" else "neutral", False, -1),
        )
        selected.setdefault(
            "mild_teasing",
            ("familiar" if any(marker in compact for marker in _TEASING_MARKERS) else "neutral", False, -1),
        )
        emoji_count = len(_EMOJI_RE.findall(compact))
        selected.setdefault(
            "emoji_density",
            ("none" if emoji_count == 0 else "low" if emoji_count == 1 else "normal", False, -1),
        )
        cjk_count = len(_CJK_RE.findall(compact))
        selected.setdefault(
            "code_switching",
            ("familiar" if _ASCII_WORD_RE.search(compact) and cjk_count >= 2 else "rare", False, -1),
        )

    if not selected:
        return None
    preferences = tuple(
        (name, value_and_explicit[0], value_and_explicit[1])
        for name, value_and_explicit in sorted(selected.items())
    )
    return UserPreferenceObservation(preferences=preferences)


def extract_explicit_user_preferences(
    value: object,
    *,
    eligible: bool,
    policy: StyleLearningPolicy | None = None,
) -> tuple[tuple[str, str], ...]:
    observation = extract_user_preference_observation(
        value,
        eligible=eligible,
        policy=policy,
        explicit_only=True,
    )
    return observation.explicit_preferences if observation is not None else ()


def approved_tokens_in_text(value: object) -> tuple[tuple[str, str], ...]:
    """Return bounded approved group tokens for transient echo handling only."""
    if type(value) is not str or not value or len(value) > 2000:
        return ()
    found: list[tuple[str, str]] = []
    for kind, approved in (
        ("address", APPROVED_ADDRESS_TOKENS),
        ("discourse", APPROVED_DISCOURSE_TOKENS),
    ):
        for token in sorted(approved, key=lambda item: (-len(item), item)):
            if token in value:
                found.append((kind, token))
            if len(found) >= 8:
                return tuple(found)
    return tuple(found)


def _length_band(length: int) -> str:
    if length <= 8:
        return "very_short"
    if length <= 18:
        return "short"
    if length <= 40:
        return "balanced"
    return "detailed"


def _directness_band(text: str) -> str:
    if any(marker in text for marker in _SOFT_MARKERS):
        return "soft"
    if any(marker in text for marker in _DIRECT_MARKERS):
        return "blunt"
    return "direct"


def _density_band(count: int, length: int, *, low: float, high: float) -> str:
    ratio = count / max(1, length)
    if count == 0 or ratio < low:
        return "none" if count == 0 else "low"
    if ratio >= high:
        return "high"
    return "medium"


def _matched_tokens(text: str, approved: frozenset[str]) -> tuple[str, ...]:
    selected: list[str] = []
    for token in sorted(approved, key=lambda item: (-len(item), item)):
        if token not in text or any(token in existing for existing in selected):
            continue
        selected.append(token)
        if len(selected) >= 2:
            break
    return tuple(selected)


def _safe_learning_text(value: object, policy: StyleLearningPolicy) -> str | None:
    if type(value) is not str or not value or len(value) > policy.max_input_chars:
        return None
    if (
        _CONTROL_RE.search(value)
        or _CQ_RE.search(value)
        or _URL_RE.search(value)
        or _RAW_ID_RE.search(value)
        or _SEPARATED_ID_RE.search(value)
        or _EMAIL_RE.search(value)
        or _IP_RE.search(value)
    ):
        return None
    compact = re.sub(r"\s+", " ", value).strip()
    if len(compact) < 2 or compact.startswith("/") or compact.lower() == "jrrp":
        return None
    lowered = compact.lower()
    if any(marker in lowered for marker in _SECRET_MARKERS):
        return None
    if any(marker in compact for marker in (*_PRIVATE_MARKERS, *_USER_PROFILE_SENSITIVE_MARKERS, *_HARASSMENT_MARKERS)):
        return None
    return compact


def _safe_nickname(value: object, policy: StyleLearningPolicy) -> bool:
    return is_safe_user_nickname(value, max_chars=policy.max_nickname_chars)
