"""Read-only archive inputs; separately stored nightly assertions and inference.

Advancing a processing cursor never rewrites, expires or deletes chat archives.
"""
from __future__ import annotations

import asyncio
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import json
import time
from threading import Event
from zoneinfo import ZoneInfo

from . import chat_archive, memory_assertions as contract
from .background_facts_extractor import contains_authentication_secret

ZONE = ZoneInfo("Asia/Shanghai")
EMPTY_BATCH = {"version": 1, "predicates": [], "rules": [], "assertions": [], "retractions": []}
MODEL_FORMAT_VERSION = "compact-memory-v1"


def model_bindings(prepared):
    """Short request-local references; durable account and evidence IDs never change."""
    sources = {s["source"]: f"s{i}" for i, s in enumerate(prepared.sources, 1)}
    accounts = {}
    for source in prepared.sources:
        accounts.setdefault(source["author"], f"u{len(accounts) + 1}")
        if source.get("subject", {}).get("type") == "account":
            accounts.setdefault(source["subject"]["id"], f"u{len(accounts) + 1}")
    for a in prepared.known:
        for field in ("subject", "object"):
            if a[field]["type"] == "account":
                accounts.setdefault(a[field]["id"], f"u{len(accounts) + 1}")
    known = {a["id"]: f"k{i}" for i, a in enumerate(prepared.known, 1)}
    return sources, accounts, known


def model_prompt(prepared, catalog, *, now):
    source_ids, accounts, known_ids = model_bindings(prepared)
    def entity(value):
        return {**value, "id": accounts.get(value["id"], value["id"])} if value["type"] == "account" else value
    sources = []
    for source in prepared.sources:
        value = {k: source[k] for k in ("nature", "text", "observed_at", "author_label", "text_truncated") if k in source}
        value.update(source=source_ids[source["source"]], author=accounts[source["author"]])
        if "subject" in source:
            value["subject"] = entity(source["subject"])
        sources.append(value)
    known = [{**a, "id": known_ids[a["id"]], "subject": entity(a["subject"]), "object": entity(a["object"]),
              "premises": [known_ids.get(p, p) for p in a["premises"]]} for a in prepared.known]
    payload = {"now": datetime.fromtimestamp(now, ZONE).isoformat(), "sources": sources, "known": known, **catalog}
    # Retain group_id for protocol callers; it is never used as an entity binding.
    payload["group_id"] = prepared.group_id
    return contract.ORGANIZATION_POLICY + "\n" + MODEL_FORMAT_POLICY + "\n资料：\n" + contract.encode(payload)


def normalize_model_batch(raw, prepared, catalog, *, diagnostics=None):
    plan = contract.parse_batch(raw)
    sources, accounts, known = ({v: k for k, v in m.items()} for m in model_bindings(prepared))
    rules = {r["id"]: r for r in catalog["rules"] + plan["rules"]}
    available = set(known.values())
    retained = []
    for a in plan["assertions"]:
        for field in ("subject", "object", "place"):
            value = a[field]
            if value and value["type"] == "account":
                value["id"] = accounts.get(value["id"], value["id"])
        for e in a["evidence"]:
            e["source"] = sources.get(e["source"], e["source"])
        for field in ("premises", "supersedes"):
            a[field] = [known.get(v, v) for v in a[field]]
        rule = rules.get(a["rule_id"])
        if a["kind"] != "asserted" and (not rule or any(p not in available for p in a["premises"])):
            if diagnostics is not None:
                diagnostics["unsupported_inferences"] += 1
            continue
        if a["kind"] == "derived" and rule and rule["assumptions"]:
            # This is a weaker claim, not a way to bypass proof requirements.
            a["kind"] = "hypothesis"
            a["confidence"]["score"] = min(a["confidence"]["score"], .75)
            if diagnostics is not None:
                diagnostics["weakened_inferences"] += 1
        retained.append(a)
        available.add(a["id"])
    if plan["assertions"] and not retained:
        raise ValueError("no supported propositions")
    plan["assertions"] = retained
    for r in plan["retractions"]:
        r["id"] = known.get(r["id"], r["id"])
        for e in r["evidence"]:
            e["source"] = sources.get(e["source"], e["source"])
    return contract.parse_batch(contract.encode(plan))


MODEL_FORMAT_POLICY = """【紧凑整理】
sources 的 s编号绑定原始来源，author 的 u编号绑定账号，known 的 k编号绑定已有命题；直接用这些编号，不编账号或复制长存储ID。本批新命题用 n1、n2 等编号。既有谓词和规则不重新定义，不为重复已有命题而重抄整条；只整理有长期回忆价值的事实、变化和有依据的推论，不逐句登记闲聊反应。不要为每条消息凑一条记忆，也不要穷举所有可能推论。
保持严格字段；JSON用紧凑格式，不添加排版换行。quote 取足以支持命题的最短连续原文，basis 简短写依据。带任何 assumptions 的规则只能产生 hypothesis，不能标 derived。
推论引用的 rule_id 必须在输入 rules 中已有，或在本次 rules 中提供完整定义；不能只写一个看起来合理的规则名。缺少可用规则时先保存有原文依据的事实。
单条格式示例（只示范结构，不是本群事实，真实来源与账号从输入选择）：
{"version":1,"predicates":[],"rules":[],"assertions":[{"id":"n1","subject":{"type":"account","id":"u1","label":"甲"},"predicate":"studies_at","object":{"type":"organization","id":"school","label":"示例大学"},"polarity":"positive","valid_time":{"type":"unknown","start":null,"end":null,"description":null},"place":null,"kind":"asserted","evidence":[{"source":"s1","quote":"我在示例大学上学"}],"premises":[],"rule_id":null,"confidence":{"score":0.8,"basis":"本人陈述"},"supersedes":[]}],"retractions":[]}
无合适新事实直接返回空数组，不重抄示例。"""


def due_day(now, hour=2, minute=30):
    local = datetime.fromtimestamp(now, ZONE)
    scheduled = local.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return (local if local >= scheduled else local - timedelta(days=1)).date().isoformat()


@dataclass(frozen=True, repr=False)
class OrganizationInput:
    group_id: int
    previous_checkpoint: str
    checkpoint: str
    complete: bool
    status: str
    sources: tuple[dict, ...] = field(default=(), repr=False)
    known: tuple[dict, ...] = field(default=(), repr=False)
    previous_legacy_checkpoint: str = ""
    legacy_checkpoint: str = ""


class MemoryOrganizationReader:
    def __init__(self, service, archive_config, *, excluded=lambda group: frozenset(), bot_id="", history_keyer=None):
        self.service, self.config = service, archive_config
        self.excluded, self.bot_id = excluded, str(bot_id)
        self.history_keyer = history_keyer or service.opaque_key

    def prepare(self, group_id, *, max_records=64):
        repo = self.service.repository_for_group(group_id)
        repo.initialize_assertions()
        state = repo.organization_state()
        read = chat_archive.read_group_jsonl_batch(self.config, group_id, state["checkpoint"],
                                                  max_records=max_records, max_files=64)
        if read.status not in {"ok", "empty"}:
            return OrganizationInput(group_id, state["checkpoint"], state["checkpoint"], False, read.status)
        excluded = self.excluded(group_id)
        sources = []
        checkpoint, complete, chars = state["checkpoint"], read.complete, 0
        for entry in read.entries:
            r = entry.record
            anchor = r.message_id or "archive:" + contract.key(entry.checkpoint)
            turn = self.service.opaque_key(group_id, "turn", anchor)
            history_turn = self.history_keyer(group_id, "turn", anchor)
            if (r.direction != "inbound" or r.user_id is None or str(r.user_id) == self.bot_id
                    or history_turn in excluded or not r.text.strip() or contains_authentication_secret(r.text)):
                checkpoint = entry.checkpoint
                continue
            if chars + min(len(r.text), 3000) > 24000 and sources:
                complete = False
                break
            sources.append({"source": turn, "message_id": r.message_id or None, "nature": "message",
                            "author": self.service.opaque_key(group_id, "speaker", r.user_id),
                            "history_author": self.history_keyer(group_id, "speaker", r.user_id),
                            "author_label": r.name, "text": r.text[:3000], "text_truncated": len(r.text) > 3000,
                            "observed_at": datetime.fromisoformat(r.ts).timestamp(), "roots": [history_turn], "legacy_roots": [turn]})
            chars += min(len(r.text), 3000)
            checkpoint = entry.checkpoint
        else:
            checkpoint = read.checkpoint or checkpoint
        previous_legacy = repo.organization_legacy_checkpoint()
        aliases = {s["source"]: s["roots"][0] for s in sources}
        legacy_limit = min(16, max_records)
        legacy = repo.legacy_assertion_sources(limit=legacy_limit, checkpoint=previous_legacy, root_aliases=aliases)
        legacy_checkpoint = legacy[-1]["checkpoint"] if legacy else previous_legacy
        complete = complete and len(legacy) < legacy_limit
        # Summaries with unresolvable original identities remain in their old
        # owner; archive processing can still extract their real originals.
        legacy = [s for s in legacy if s["roots_complete"]]
        sources.extend(s for s in legacy if not set(s["roots"]) & excluded)
        topic = " ".join(s["text"][:150] for s in sources)
        known = repo.query_assertions(query=topic, limit=48, excluded=excluded) if sources else []
        # References suffice for planning. The DB retains complete evidence;
        # repeated quotes/root arrays need not expand every future model input.
        known = [{k: a[k] for k in ("id", "subject", "predicate", "object", "polarity", "valid_time", "place",
                                    "kind", "confidence", "premises", "rule_id", "status")} for a in known]
        retained, size = [], 0
        for a in known:
            length = len(contract.encode(a))
            if size + length > 24000:
                break
            retained.append(a)
            size += length
        return OrganizationInput(group_id, state["checkpoint"], checkpoint, complete, "ok",
                                 tuple(sources), tuple(retained), previous_legacy, legacy_checkpoint)

    def apply(self, prepared, raw_plan, *, completed_day="", now=None, commit_allowed=lambda: True, observe=None):
        if type(prepared) is not OrganizationInput or prepared.status != "ok":
            raise ValueError("invalid organization input")
        if any(set(s["roots"]) & self.excluded(prepared.group_id) for s in prepared.sources):
            raise ValueError("sources changed")
        repo = self.service.repository_for_group(prepared.group_id)
        diagnostics = Counter()
        plan = normalize_model_batch(raw_plan, prepared, repo.assertion_catalog(), diagnostics=diagnostics)
        if observe is not None:
            observe(diagnostics)
        if not commit_allowed():
            raise ValueError("organization stopped")
        return repo.commit_organization(
            plan, prepared.sources, group_id=prepared.group_id, checkpoint=prepared.checkpoint,
            completed_day=completed_day, now=now, expected_checkpoint=prepared.previous_checkpoint,
            legacy_checkpoint=prepared.legacy_checkpoint, expected_legacy_checkpoint=prepared.previous_legacy_checkpoint,
            commit_allowed=commit_allowed)


@dataclass(frozen=True)
class OrganizationPolicy:
    enabled: bool = False
    hour: int = 2
    minute: int = 30
    max_calls_per_group_day: int = 16
    max_run_seconds: int = 900
    timeout_seconds: int = 90

    def __post_init__(self):
        for value, low, high in ((self.hour, 0, 23), (self.minute, 0, 59),
                                 (self.max_calls_per_group_day, 1, 128), (self.max_run_seconds, 30, 7200),
                                 (self.timeout_seconds, 5, 300)):
            if type(value) is not int or not low <= value <= high:
                raise ValueError("invalid organization policy")


def load_policy(values, *, learning_enabled=False):
    def integer(name, default, low, high):
        try:
            return max(low, min(high, int(values.get(name, default))))
        except (ValueError, TypeError):
            return default
    return OrganizationPolicy(
        enabled=str(values.get("MEMORY_ORGANIZATION_ENABLED", str(learning_enabled))).lower() in {"true", "1", "yes", "on"},
        hour=integer("MEMORY_ORGANIZATION_HOUR", 2, 0, 23), minute=integer("MEMORY_ORGANIZATION_MINUTE", 30, 0, 59),
        max_calls_per_group_day=integer("MEMORY_ORGANIZATION_MAX_CALLS_PER_GROUP_DAY", 16, 1, 128),
        max_run_seconds=integer("MEMORY_ORGANIZATION_MAX_RUN_SECONDS", 900, 30, 7200),
        timeout_seconds=integer("MEMORY_ORGANIZATION_TIMEOUT_SECONDS", 90, 5, 300))


class MemoryOrganizationCoordinator:
    """Single background worker, durable cursors/call budget, restart catch-up."""
    def __init__(self, reader, generate, groups, *, policy=None, now=time.time, poll_seconds=30):
        self.reader, self.generate, self.groups = reader, generate, groups
        self.policy = policy or OrganizationPolicy()
        self.now, self.poll_seconds = now, poll_seconds
        self._stop = Event()
        self._task = None
        self._counts = Counter()
        self._active = False

    def start(self):
        if self.policy.enabled and (self._task is None or self._task.done()) and not self._stop.is_set():
            self._task = asyncio.create_task(self._loop())

    async def _loop(self):
        while not self._stop.is_set():
            try:
                await self.run_due()
            except asyncio.CancelledError:
                raise
            except Exception:
                self._counts["error"] += 1
            await asyncio.sleep(self.poll_seconds)

    async def run_due(self):
        if not self.policy.enabled or self._stop.is_set():
            return
        day = due_day(self.now(), self.policy.hour, self.policy.minute)
        for group in sorted(set(self.groups())):
            if self._stop.is_set():
                break
            try:
                status = await self.run_group(group, day)
                self._counts[status] += 1
            except asyncio.CancelledError:
                raise
            except Exception:
                self._counts["error"] += 1

    async def run_group(self, group, day):
        repo = self.reader.service.repository_for_group(group)
        await asyncio.to_thread(repo.initialize_assertions)
        state = await asyncio.to_thread(repo.organization_state)
        if state["completed_day"] >= day:
            return "up_to_date"
        attempt = await asyncio.to_thread(repo.organization_attempt, day)
        recovery = await asyncio.to_thread(repo.organization_recovery, day)
        if attempt["calls"] >= self.policy.max_calls_per_group_day:
            return "budget_exhausted"
        if attempt["updated_at"] and self.now() - attempt["updated_at"] < 300:
            return "retry_later"
        started = time.monotonic()
        self._active = True
        stage = "read"
        try:
            for _ in range(256):
                if self._stop.is_set():
                    return "cancelled"
                stage = "read"
                prepared = await asyncio.to_thread(self.reader.prepare, group, max_records=recovery["limit"])
                if prepared.status != "ok":
                    return "archive_unavailable"
                raw, calls = contract.encode(EMPTY_BATCH), attempt["calls"]
                if prepared.sources:
                    fingerprint = contract.key(MODEL_FORMAT_VERSION, prepared.sources, prepared.known)
                    if recovery.get("blocked") == fingerprint:
                        return "blocked_batch"
                    calls = await asyncio.to_thread(repo.reserve_organization_call, day, self.policy.max_calls_per_group_day, now=self.now())
                    if not calls:
                        return "budget_exhausted"
                    prompt = model_prompt(prepared, await asyncio.to_thread(repo.assertion_catalog), now=self.now())
                    self._counts["provider_calls"] += 1
                    stage = "provider"
                    raw = await asyncio.to_thread(self.generate, prompt, group)
                if self._stop.is_set():
                    return "cancelled"
                bounded = calls >= self.policy.max_calls_per_group_day or time.monotonic() - started >= self.policy.max_run_seconds
                stage = "validation_commit"
                stored = await asyncio.to_thread(self.reader.apply, prepared, raw,
                    completed_day=day if prepared.complete or bounded else "", now=self.now(), commit_allowed=lambda: not self._stop.is_set(),
                    observe=lambda counts: self._counts.update(counts))
                self._counts["stored"] += stored
                if prepared.complete:
                    return "complete"
                if bounded:
                    return "partial"
                # Explicit yield between chunks keeps reply tasks responsive.
                await asyncio.sleep(0)
            return "partial"
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            # Keep the last successfully committed cursor. Retry with the same
            # durable daily budget after a cooldown; never spin on bad output.
            self._counts[stage + "_error"] += 1
            if stage == "validation_commit" and prepared.sources:
                code = {"assumptions require hypothesis": "assumption_kind", "unverified quote": "quote",
                        "predicate type mismatch": "predicate", "unbound account": "account",
                        "registry definition conflict": "registry", "unknown or cyclic premise": "premise"}.get(str(exc),
                            "json" if isinstance(exc, json.JSONDecodeError) else "schema_or_commit")
                self._counts["invalid_" + code] += 1
                await asyncio.to_thread(repo.record_organization_failure, day, min(recovery["limit"], len(prepared.sources)),
                                        fingerprint, now=self.now())
            return "error"
        finally:
            self._active = False

    async def shutdown(self, *, timeout_seconds=5):
        self._stop.set()
        if self._task is not None:
            self._task.cancel()
            try:
                await asyncio.wait_for(self._task, timeout=timeout_seconds)
            except (asyncio.CancelledError, asyncio.TimeoutError):
                pass

    def health(self):
        return {"enabled": self.policy.enabled, "running": bool(self._task and not self._task.done()),
                "active": self._active, "schedule": f"{self.policy.hour:02d}:{self.policy.minute:02d}",
                "timezone": "Asia/Shanghai", "counts": dict(self._counts)}
