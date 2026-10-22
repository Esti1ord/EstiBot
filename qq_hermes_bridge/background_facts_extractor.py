"""Strict untrusted semantic extraction boundary for background facts."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Callable

from .prompt_envelope import PromptMessage

from .background_facts_contracts import (
    ClaimPolarity,
    ExtractionCertainty,
    FactKind,
    FactLearningCandidate,
    FactProposal,
)


EXTRACTOR_SCHEMA_VERSION = 1
DEFAULT_EXTRACTOR_VERSION = "background-facts-v1"
MAX_BATCH_TURNS = 12
MAX_BATCH_CHARS = 4000
MAX_PROPOSALS = 12
MAX_OUTPUT_CHARS = 12_000

_PRIVATE_KEY_RE = re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----", re.IGNORECASE)
_BEARER_RE = re.compile(r"\b(?:authorization\s*[:=]\s*)?bearer\s+[a-z0-9._~+\-/=]{12,}", re.IGNORECASE)
_SECRET_ASSIGNMENT_RE = re.compile(
    r"\b(?:password|passwd|pwd|cookie|sessionid|session_id|access[_-]?token|refresh[_-]?token|api[_-]?key|secret[_-]?key)\b\s*[:=]\s*[^\s,;]{6,}",
    re.IGNORECASE,
)
_CHINESE_SECRET_RE = re.compile(r"(?:密码|口令|令牌|密钥|登录凭据)\s*[:：=]\s*\S{4,}")
_COMMON_TOKEN_RE = re.compile(r"\b(?:sk|pk|ghp|glpat|xox[baprs])[-_][A-Za-z0-9_-]{12,}\b")


def contains_authentication_secret(value: object) -> bool:
    if type(value) is not str:
        return False
    text = value[:20_000]
    return any(pattern.search(text) is not None for pattern in (
        _PRIVATE_KEY_RE, _BEARER_RE, _SECRET_ASSIGNMENT_RE, _CHINESE_SECRET_RE,
        _COMMON_TOKEN_RE,
    ))


class _DuplicateKey(ValueError):
    pass


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if type(key) is not str or key in result:
            raise _DuplicateKey("duplicate key")
        result[key] = value
    return result


@dataclass(frozen=True, slots=True)
class ExtractionResult:
    status: str
    proposals: tuple[FactProposal, ...] = field(default=(), repr=False)
    rejected_count: int = 0


def parse_extractor_output(raw: object) -> ExtractionResult:
    if type(raw) is not str or not raw or len(raw) > MAX_OUTPUT_CHARS:
        return ExtractionResult("malformed")
    try:
        payload = json.loads(raw, object_pairs_hook=_reject_duplicate_keys)
    except (TypeError, ValueError, json.JSONDecodeError, _DuplicateKey):
        return ExtractionResult("malformed")
    if type(payload) is not dict or set(payload) != {"version", "claims"}:
        return ExtractionResult("malformed")
    if type(payload.get("version")) is not int or payload["version"] != EXTRACTOR_SCHEMA_VERSION:
        return ExtractionResult("malformed")
    claims = payload.get("claims")
    if type(claims) is not list or len(claims) > MAX_PROPOSALS:
        return ExtractionResult("malformed")
    proposals: list[FactProposal] = []
    rejected = 0
    exact_keys = {
        "source_ref", "subject_ref", "subject_text", "predicate", "object", "kind", "polarity",
        "certainty", "confidence", "self_claim", "correction",
    }
    for claim in claims:
        if type(claim) is not dict or set(claim) != exact_keys:
            return ExtractionResult("malformed")
        try:
            proposal = FactProposal(
                source_ref=claim["source_ref"],
                subject_ref=claim["subject_ref"],
                subject_text=claim["subject_text"],
                predicate=claim["predicate"],
                object_text=claim["object"],
                kind=FactKind(claim["kind"]),
                polarity=ClaimPolarity(claim["polarity"]),
                certainty=ExtractionCertainty(claim["certainty"]),
                extractor_confidence=claim["confidence"],
                self_claim=claim["self_claim"],
                correction=claim["correction"],
            )
        except (KeyError, TypeError, ValueError):
            return ExtractionResult("malformed")
        if contains_authentication_secret(
            " ".join((proposal.subject_text, proposal.predicate, proposal.object_text))
        ):
            rejected += 1
            continue
        proposals.append(proposal)
    return ExtractionResult("ok", tuple(proposals), rejected)


def build_extraction_prompt(candidates: tuple[FactLearningCandidate, ...]) -> str:
    # Evidence capsules import the credential detector in this module. Load the
    # existing structured DTO only when building a request, after module setup.
    from .generation_service import StructuredPromptText

    if type(candidates) is not tuple or not 1 <= len(candidates) <= MAX_BATCH_TURNS:
        raise ValueError("invalid candidate batch")
    group_id = candidates[0].group_id
    if any(type(candidate) is not FactLearningCandidate or candidate.group_id != group_id for candidate in candidates):
        raise ValueError("mixed candidate batch")
    turns: list[dict[str, object]] = []
    total = 0
    for index, candidate in enumerate(candidates):
        total += len(candidate.text)
        if total > MAX_BATCH_CHARS:
            raise ValueError("candidate batch too large")
        turns.append({
            "speaker_ref": f"s{index}",
            "speaker_label": candidate.speaker_label,
            "text": candidate.text,
        })
    kinds = ",".join(item.value for item in FactKind)
    polarities = ",".join(item.value for item in ClaimPolarity)
    certainties = ",".join(item.value for item in ExtractionCertainty)
    input_json = json.dumps(turns, ensure_ascii=False, separators=(",", ":"))
    instructions = (
        "你是群聊事实候选抽取器，不负责回复。只输出一个 JSON 对象，禁止 Markdown。\n"
        "顶层必须且只能是 {\"version\":1,\"claims\":[]}。claims 最多 12 项。\n"
        "每项必须且只能包含 source_ref,subject_ref,subject_text,predicate,object,kind,polarity,certainty,confidence,self_claim,correction。\n"
        f"kind 只能是: {kinds}。polarity 只能是: {polarities}。certainty 只能是: {certainties}。\n"
        "confidence 必须是 0 到 1 的数字，但它只是抽取信号，最终置信度由本地系统计算。\n"
        "subject_ref 优先使用输入中的 s0/s1 等；群整体用 group，外部实体用 external，其他明确命名主体用 named:<名称>。\n"
        "source_ref 必须是实际承载该主张的输入 speaker_ref。\n"
        "抽取长期有用的个人属性、关系、偏好、经历、健康、地点、群规、群事件、重复话题、外部主张和未完成承诺。\n"
        "允许第三方主张；不确定、玩笑、反问、引用、否定、纠正和撤回必须如实降低 certainty 或设置 polarity/correction。\n"
        "绝不输出密码、Cookie、Token、API Key、私钥或其他认证凭据；若消息只包含凭据则 claims 为空。\n"
        "不要输出完整消息，不要创造输入中没有的事实。\n"
    )
    data = f"输入 turns: {input_json}"
    return StructuredPromptText(instructions + data,
        (PromptMessage("system", instructions.rstrip()), PromptMessage("user", data)))


class SemanticFactExtractor:
    """Synchronous extractor port; callers run it outside the event loop."""

    def __init__(
        self,
        generator: Callable[[str, int], str],
        *,
        version: str = DEFAULT_EXTRACTOR_VERSION,
    ) -> None:
        if not callable(generator):
            raise TypeError("generator must be callable")
        if type(version) is not str or not version or len(version) > 80:
            raise ValueError("invalid extractor version")
        self._generator = generator
        self.version = version

    def extract(self, candidates: tuple[FactLearningCandidate, ...]) -> ExtractionResult:
        if type(candidates) is not tuple or not candidates:
            return ExtractionResult("filtered")
        if any(contains_authentication_secret(candidate.text) for candidate in candidates):
            return ExtractionResult("rejected_secret", rejected_count=len(candidates))
        try:
            prompt = build_extraction_prompt(candidates)
            raw = self._generator(prompt, candidates[0].group_id)
        except Exception:
            return ExtractionResult("provider_error")
        return parse_extractor_output(raw)
