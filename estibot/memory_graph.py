"""Per-group SQLite Entity-Alias-Relation-Episode memory graph with hybrid recall.

Each group gets an isolated SQLite database at ``groups/<group_id>/memory_graph.sqlite3``
storing:
- ``entities``: canonical people (multi-QQ alt accounts), slang/memes, topics, events
- ``aliases``: nicknames, homophones, abbreviations, and ``qq:<id>`` account bindings
- ``claims``: atomic facts and typed relations with confidence and ``superseded_by`` history
- ``episodes`` + ``episodes_fts``: distilled episodic summaries with FTS5 + dense vector recall
- ``distill_state``: incremental cursor and nightly deep-review telemetry
"""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import struct
import threading
import unicodedata
import uuid
from typing import Any

_SCHEMA_VERSION = 1
_VEC_DIM = 192
_VALID_KINDS = frozenset({"person", "slang", "event", "topic"})
_VALID_ENTITY_STATUSES = frozenset({"candidate", "needs_review", "confirmed", "locked", "archived"})
_VALID_CLAIM_STATUSES = frozenset({"candidate", "confirmed", "locked", "superseded"})
_DB_LOCKS_GUARD = threading.Lock()
_DB_LOCKS: dict[str, threading.Lock] = {}


def _lock_for(path: Path) -> threading.Lock:
    key = str(path.resolve())
    with _DB_LOCKS_GUARD:
        lock = _DB_LOCKS.get(key)
        if lock is None:
            lock = threading.Lock()
            _DB_LOCKS[key] = lock
        return lock


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def normalize_alias(text: object) -> str:
    s = unicodedata.normalize("NFKC", str(text or "")).strip().casefold()
    s = re.sub(r"\s+", " ", s)
    return s


def _clip(text: object, limit: int) -> str:
    s = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(s) <= limit:
        return s
    return s[: max(1, limit - 1)].rstrip() + "…"


def _hash_embed(text: str) -> bytes:
    """Deterministic lightweight char/word n-gram dense vector (L2-normalized float32)."""
    vec = [0.0] * _VEC_DIM
    norm = normalize_alias(text)
    if not norm:
        return struct.pack(f"<{_VEC_DIM}f", *vec)
    compact = re.sub(r"\s+", "", norm)
    grams: list[str] = []
    # Character bigrams & trigrams (works well for Chinese & mixed CJK/ASCII)
    for n in (2, 3):
        for i in range(max(0, len(compact) - n + 1)):
            grams.append(compact[i : i + n])
    # Word tokens for ASCII/pinyin/English
    for tok in re.findall(r"[a-z0-9_]{2,}", norm):
        grams.append("w:" + tok)
    if not grams:
        grams = [compact]
    for g in grams:
        digest = hashlib.blake2b(g.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "little") % _VEC_DIM
        sign = 1.0 if (digest[4] & 1) else -1.0
        vec[idx] += sign
    norm_val = math.sqrt(sum(v * v for v in vec))
    if norm_val > 1e-9:
        vec = [v / norm_val for v in vec]
    return struct.pack(f"<{_VEC_DIM}f", *vec)


def _cosine(a_blob: bytes | None, b_blob: bytes | None) -> float:
    if not a_blob or not b_blob or len(a_blob) != len(b_blob):
        return 0.0
    dim = len(a_blob) // 4
    va = struct.unpack(f"<{dim}f", a_blob)
    vb = struct.unpack(f"<{dim}f", b_blob)
    return float(sum(x * y for x, y in zip(va, vb)))


class MemoryGraphStore:
    def __init__(self, group_config_dir: Path, group_id: int) -> None:
        self.group_id = int(group_id)
        self.group_dir = Path(group_config_dir) / str(self.group_id)
        self.db_path = self.group_dir / "memory_graph.sqlite3"
        self._lock = _lock_for(self.db_path)

    def _connect(self) -> sqlite3.Connection:
        self.group_dir.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
        self._ensure_schema(conn)
        try:
            os.chmod(self.db_path, 0o600)
        except OSError:
            pass
        return conn

    def _ensure_schema(self, conn: sqlite3.Connection) -> None:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS entities (
                id TEXT PRIMARY KEY,
                kind TEXT NOT NULL,
                canonical_name TEXT NOT NULL,
                summary TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'confirmed',
                confidence REAL NOT NULL DEFAULT 0.75,
                mentions INTEGER NOT NULL DEFAULT 1,
                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS aliases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entity_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
                alias TEXT NOT NULL,
                alias_norm TEXT NOT NULL,
                alias_kind TEXT NOT NULL DEFAULT 'nickname',
                confidence REAL NOT NULL DEFAULT 0.8,
                source TEXT NOT NULL DEFAULT 'auto',
                UNIQUE(entity_id, alias_norm)
            );
            CREATE INDEX IF NOT EXISTS idx_aliases_norm ON aliases(alias_norm);
            CREATE INDEX IF NOT EXISTS idx_aliases_entity ON aliases(entity_id);
            CREATE TABLE IF NOT EXISTS claims (
                id TEXT PRIMARY KEY,
                subject_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
                predicate TEXT NOT NULL,
                object_text TEXT NOT NULL,
                object_entity_id TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'confirmed',
                confidence REAL NOT NULL DEFAULT 0.75,
                evidence_date TEXT NOT NULL DEFAULT '',
                superseded_by TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT 'auto',
                updated_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_claims_subject ON claims(subject_id);
            CREATE TABLE IF NOT EXISTS episodes (
                id TEXT PRIMARY KEY,
                ts_start TEXT NOT NULL DEFAULT '',
                ts_end TEXT NOT NULL DEFAULT '',
                title TEXT NOT NULL,
                summary TEXT NOT NULL,
                entity_ids_json TEXT NOT NULL DEFAULT '[]',
                keywords TEXT NOT NULL DEFAULT '',
                embedding BLOB,
                created_at TEXT NOT NULL
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS episodes_fts USING fts5(
                episode_id UNINDEXED,
                title,
                summary,
                keywords
            );
            CREATE TABLE IF NOT EXISTS distill_state (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )

    def get_state(self, key: str, default: str = "") -> str:
        if not self.db_path.exists():
            return default
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT value FROM distill_state WHERE key = ?", (key,)).fetchone()
            return str(row["value"]) if row else default

    def set_state(self, key: str, value: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO distill_state(key, value) VALUES(?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, str(value)),
            )

    def get_style_profile(self) -> dict[str, Any]:
        if not self.db_path.exists():
            return {"profile": "", "locked": False, "updated_at": "", "model": ""}
        with self._lock, self._connect() as conn:
            rows = {
                str(r["key"]): str(r["value"])
                for r in conn.execute(
                    "SELECT key, value FROM distill_state WHERE key IN "
                    "('group_style_profile', 'group_style_locked', 'group_style_at', 'group_style_model')"
                ).fetchall()
            }
            return {
                "profile": rows.get("group_style_profile", ""),
                "locked": rows.get("group_style_locked", "") == "1",
                "updated_at": rows.get("group_style_at", ""),
                "model": rows.get("group_style_model", ""),
            }

    def set_style_profile(
        self,
        profile: str,
        *,
        locked: bool | None = None,
        model: str = "",
    ) -> dict[str, Any]:
        clean = _clip(profile, 600)
        now = _now_iso()
        with self._lock, self._connect() as conn:
            def _put(k: str, v: str) -> None:
                conn.execute(
                    "INSERT INTO distill_state(key, value) VALUES(?, ?) "
                    "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                    (k, v),
                )
            _put("group_style_profile", clean)
            _put("group_style_at", now)
            if model:
                _put("group_style_model", str(model))
            if locked is not None:
                _put("group_style_locked", "1" if locked else "0")
        return self.get_style_profile()

    def _find_entity_unlocked(
        self,
        conn: sqlite3.Connection,
        *,
        kind: str | None = None,
        names: list[str] | None = None,
    ) -> sqlite3.Row | None:
        norms = [normalize_alias(n) for n in (names or []) if normalize_alias(n)]
        if not norms:
            return None
        placeholders = ",".join("?" for _ in norms)
        # Prefer exact qq_id alias match first, then same-kind alias/name match,
        # then cross-kind canonical/alias match (including archived tombstones so rejected items aren't resurrected).
        qq_norms = [n for n in norms if n.startswith("qq:")]
        if qq_norms:
            qp = ",".join("?" for _ in qq_norms)
            row = conn.execute(
                f"SELECT e.* FROM entities e JOIN aliases a ON a.entity_id = e.id "
                f"WHERE a.alias_norm IN ({qp}) "
                f"ORDER BY (e.status = 'locked') DESC, (e.status != 'archived') DESC, e.mentions DESC LIMIT 1",
                qq_norms,
            ).fetchone()
            if row:
                return row
        params: list[Any] = list(norms)
        kind_sql = ""
        if kind:
            kind_sql = " AND e.kind = ?"
            params.append(kind)
        row = conn.execute(
            f"SELECT e.* FROM entities e JOIN aliases a ON a.entity_id = e.id "
            f"WHERE a.alias_norm IN ({placeholders}){kind_sql} "
            f"ORDER BY (e.status = 'locked') DESC, (e.status != 'archived') DESC, e.mentions DESC LIMIT 1",
            params,
        ).fetchone()
        if row:
            return row
        params2: list[Any] = list(norms)
        if kind:
            params2.append(kind)
        row = conn.execute(
            f"SELECT * FROM entities WHERE lower(canonical_name) IN ({placeholders})"
            f"{' AND kind = ?' if kind else ''} "
            f"ORDER BY (status = 'locked') DESC, (status != 'archived') DESC, mentions DESC LIMIT 1",
            params2,
        ).fetchone()
        if row:
            return row
        # Fallback: cross-kind match on exact canonical_name so confirmed/rejected terms don't respawn under another kind
        return conn.execute(
            f"SELECT * FROM entities WHERE lower(canonical_name) IN ({placeholders}) "
            f"ORDER BY (status = 'locked') DESC, (status != 'archived') DESC, mentions DESC LIMIT 1",
            list(norms),
        ).fetchone()

    def upsert_entity(
        self,
        *,
        kind: str,
        canonical_name: str,
        summary: str = "",
        aliases: list[tuple[str, str]] | list[str] | None = None,
        confidence: float = 0.78,
        status: str = "confirmed",
        source: str = "auto",
    ) -> str:
        clean_kind = kind if kind in _VALID_KINDS else "topic"
        clean_name = _clip(canonical_name, 60)
        if not clean_name:
            raise ValueError("empty canonical_name")
        clean_summary = _clip(summary, 280)
        clean_status = status if status in _VALID_ENTITY_STATUSES else "confirmed"
        conf = max(0.05, min(1.0, float(confidence)))
        parsed_aliases: list[tuple[str, str]] = []
        for item in aliases or []:
            if isinstance(item, (tuple, list)) and len(item) >= 2:
                a_text, a_kind = str(item[0]).strip(), str(item[1]).strip() or "nickname"
            else:
                a_text, a_kind = str(item).strip(), "nickname"
            if a_text:
                parsed_aliases.append((_clip(a_text, 60), a_kind))
        search_names = [clean_name] + [a for a, _ in parsed_aliases]
        now = _now_iso()

        with self._lock, self._connect() as conn:
            existing = self._find_entity_unlocked(conn, kind=clean_kind, names=search_names)
            if existing is None:
                entity_id = f"{clean_kind}:{uuid.uuid4().hex[:8]}"
                conn.execute(
                    "INSERT INTO entities(id, kind, canonical_name, summary, status, confidence, mentions, first_seen, last_seen, updated_at) "
                    "VALUES(?, ?, ?, ?, ?, ?, 1, ?, ?, ?)",
                    (entity_id, clean_kind, clean_name, clean_summary, clean_status, conf, now, now, now),
                )
            else:
                entity_id = str(existing["id"])
                # Never resurrect archived/rejected tombstones from automated distillation
                if existing["status"] == "archived" and source != "manual":
                    return entity_id
                human_protected = existing["status"] == "locked" or float(existing["confidence"] or 0) >= 0.99
                next_name = existing["canonical_name"] if (human_protected and source != "manual") else (
                    clean_name if source == "manual" else existing["canonical_name"]
                )
                next_summary = existing["summary"]
                if clean_summary and (not human_protected or source == "manual"):
                    if not next_summary or source == "manual" or len(clean_summary) >= len(next_summary):
                        next_summary = clean_summary
                next_status = existing["status"]
                if source == "manual":
                    next_status = clean_status
                elif not human_protected:
                    if next_status in {"candidate", "needs_review"} and clean_status == "confirmed":
                        next_status = "confirmed"
                    elif next_status == "candidate" and clean_status != "needs_review" and int(existing["mentions"]) >= 1:
                        next_status = "confirmed"
                next_conf = 1.0 if (source == "manual" and clean_status in {"confirmed", "locked"}) else max(float(existing["confidence"]), conf)
                conn.execute(
                    "UPDATE entities SET canonical_name=?, summary=?, status=?, confidence=?, mentions=mentions+1, last_seen=?, updated_at=? WHERE id=?",
                    (next_name, next_summary, next_status, next_conf, now, now, entity_id),
                )
            # Ensure canonical_name and all aliases are indexed in aliases table
            all_aliases = [(clean_name, "canonical")] + parsed_aliases
            for a_text, a_kind in all_aliases:
                a_norm = normalize_alias(a_text)
                if not a_norm:
                    continue
                conn.execute(
                    "INSERT INTO aliases(entity_id, alias, alias_norm, alias_kind, confidence, source) "
                    "VALUES(?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT(entity_id, alias_norm) DO UPDATE SET confidence = MAX(confidence, excluded.confidence)",
                    (entity_id, a_text, a_norm, a_kind, conf, source),
                )
            return entity_id

    def add_claim(
        self,
        *,
        subject_id: str,
        predicate: str,
        object_text: str,
        object_entity_id: str = "",
        confidence: float = 0.78,
        evidence_date: str = "",
        status: str = "confirmed",
        source: str = "auto",
        supersedes_text: str = "",
    ) -> str:
        pred = _clip(predicate or "fact", 48)
        obj = _clip(object_text, 240)
        if not subject_id or not obj:
            raise ValueError("invalid claim")
        clean_status = status if status in _VALID_CLAIM_STATUSES else "confirmed"
        conf = max(0.05, min(1.0, float(confidence)))
        ev_date = _clip(evidence_date or _now_iso()[:10], 24)
        now = _now_iso()

        with self._lock, self._connect() as conn:
            # Deduplicate same subject + normalized object_text
            norm_obj = normalize_alias(obj)
            rows = conn.execute(
                "SELECT * FROM claims WHERE subject_id = ? AND status != 'superseded'",
                (subject_id,),
            ).fetchall()
            for r in rows:
                if normalize_alias(r["object_text"]) == norm_obj:
                    next_status = r["status"]
                    if next_status == "candidate" and (clean_status == "confirmed" or source == "manual"):
                        next_status = "confirmed"
                    if source == "manual":
                        next_status = clean_status
                    conn.execute(
                        "UPDATE claims SET confidence = MAX(confidence, ?), status = ?, evidence_date = ?, updated_at = ? WHERE id = ?",
                        (conf, next_status, ev_date, now, r["id"]),
                    )
                    return str(r["id"])

            claim_id = f"clm:{uuid.uuid4().hex[:8]}"
            conn.execute(
                "INSERT INTO claims(id, subject_id, predicate, object_text, object_entity_id, status, confidence, evidence_date, superseded_by, source, updated_at) "
                "VALUES(?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?)",
                (claim_id, subject_id, pred, obj, object_entity_id or "", clean_status, conf, ev_date, source, now),
            )
            if supersedes_text:
                sup_norm = normalize_alias(supersedes_text)
                for r in rows:
                    if r["status"] == "locked" and source != "manual":
                        continue
                    r_norm = normalize_alias(r["object_text"])
                    if sup_norm and (sup_norm in r_norm or r_norm in sup_norm):
                        conn.execute(
                            "UPDATE claims SET status = 'superseded', superseded_by = ?, updated_at = ? WHERE id = ?",
                            (claim_id, now, r["id"]),
                        )
            return claim_id

    def merge_entities(self, keep_id: str, drop_id: str, *, allow_locked: bool = False) -> bool:
        if not keep_id or not drop_id or keep_id == drop_id:
            return False
        now = _now_iso()
        with self._lock, self._connect() as conn:
            keep = conn.execute("SELECT * FROM entities WHERE id = ?", (keep_id,)).fetchone()
            drop = conn.execute("SELECT * FROM entities WHERE id = ?", (drop_id,)).fetchone()
            if not keep or not drop:
                return False
            if drop["status"] == "locked" and not allow_locked:
                return False
            # Move aliases
            for a in conn.execute("SELECT * FROM aliases WHERE entity_id = ?", (drop_id,)).fetchall():
                conn.execute(
                    "INSERT INTO aliases(entity_id, alias, alias_norm, alias_kind, confidence, source) "
                    "VALUES(?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT(entity_id, alias_norm) DO UPDATE SET confidence = MAX(confidence, excluded.confidence)",
                    (keep_id, a["alias"], a["alias_norm"], a["alias_kind"], a["confidence"], a["source"]),
                )
            # Also preserve drop.canonical_name as an alias
            dn = normalize_alias(drop["canonical_name"])
            if dn:
                conn.execute(
                    "INSERT INTO aliases(entity_id, alias, alias_norm, alias_kind, confidence, source) "
                    "VALUES(?, ?, ?, 'nickname', 0.9, 'manual') ON CONFLICT(entity_id, alias_norm) DO NOTHING",
                    (keep_id, drop["canonical_name"], dn),
                )
            # Move claims
            conn.execute("UPDATE claims SET subject_id = ?, updated_at = ? WHERE subject_id = ?", (keep_id, now, drop_id))
            conn.execute("UPDATE claims SET object_entity_id = ?, updated_at = ? WHERE object_entity_id = ?", (keep_id, now, drop_id))
            # Merge summary & mentions
            summary = keep["summary"] or drop["summary"]
            mentions = int(keep["mentions"]) + int(drop["mentions"])
            conn.execute(
                "UPDATE entities SET summary = ?, mentions = ?, last_seen = ?, updated_at = ? WHERE id = ?",
                (summary, mentions, max(str(keep["last_seen"]), str(drop["last_seen"])), now, keep_id),
            )
            conn.execute("DELETE FROM entities WHERE id = ?", (drop_id,))
            return True

    def update_entity(
        self,
        entity_id: str,
        *,
        canonical_name: str | None = None,
        summary: str | None = None,
        status: str | None = None,
        confidence: float | None = None,
        add_alias: str | None = None,
        alias_kind: str = "nickname",
        alias_source: str = "manual",
        remove_alias: str | None = None,
    ) -> bool:
        now = _now_iso()
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM entities WHERE id = ?", (entity_id,)).fetchone()
            if not row:
                return False
            next_name = _clip(canonical_name, 60) if canonical_name is not None and canonical_name.strip() else row["canonical_name"]
            next_summary = _clip(summary, 280) if summary is not None else row["summary"]
            next_status = status if status in _VALID_ENTITY_STATUSES else row["status"]
            next_conf = max(0.05, min(1.0, float(confidence))) if confidence is not None else float(row["confidence"])
            conn.execute(
                "UPDATE entities SET canonical_name = ?, summary = ?, status = ?, confidence = ?, updated_at = ? WHERE id = ?",
                (next_name, next_summary, next_status, next_conf, now, entity_id),
            )
            if add_alias and add_alias.strip():
                a_text = _clip(add_alias.strip(), 60)
                a_norm = normalize_alias(a_text)
                if a_norm:
                    a_conf = 1.0 if alias_source == "manual" else 0.88
                    conn.execute(
                        "INSERT INTO aliases(entity_id, alias, alias_norm, alias_kind, confidence, source) "
                        "VALUES(?, ?, ?, ?, ?, ?) "
                        "ON CONFLICT(entity_id, alias_norm) DO UPDATE SET confidence = max(aliases.confidence, excluded.confidence), "
                        "source = CASE WHEN aliases.source = 'manual' THEN 'manual' ELSE excluded.source END",
                        (entity_id, a_text, a_norm, alias_kind, a_conf, alias_source),
                    )
            if remove_alias and remove_alias.strip():
                conn.execute(
                    "DELETE FROM aliases WHERE entity_id = ? AND alias_norm = ?",
                    (entity_id, normalize_alias(remove_alias)),
                )
            return True

    def delete_entity(self, entity_id: str) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM entities WHERE id = ?", (entity_id,))
            return cur.rowcount > 0

    def delete_claim(self, claim_id: str) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM claims WHERE id = ?", (claim_id,))
            return cur.rowcount > 0

    def supersede_claim(self, claim_id: str, reason_id: str = "nightly_review") -> bool:
        now = _now_iso()
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT status FROM claims WHERE id = ?", (claim_id,)).fetchone()
            if not row or row["status"] == "locked":
                return False
            conn.execute(
                "UPDATE claims SET status = 'superseded', superseded_by = ?, updated_at = ? WHERE id = ?",
                (reason_id, now, claim_id),
            )
            return True

    def add_episode(
        self,
        *,
        title: str,
        summary: str,
        ts_start: str = "",
        ts_end: str = "",
        entity_ids: list[str] | None = None,
        keywords: list[str] | str | None = None,
    ) -> str:
        clean_title = _clip(title, 90)
        clean_summary = _clip(summary, 420)
        if not clean_title or not clean_summary:
            raise ValueError("empty episode")
        kw_str = ", ".join(_clip(k, 32) for k in keywords if str(k).strip()) if isinstance(keywords, list) else _clip(keywords or "", 180)
        ent_json = json.dumps(list(dict.fromkeys(str(e) for e in (entity_ids or []) if e)), ensure_ascii=False)
        embed_blob = _hash_embed(f"{clean_title} {clean_summary} {kw_str}")
        ep_id = f"ep:{uuid.uuid4().hex[:8]}"
        now = _now_iso()

        with self._lock, self._connect() as conn:
            # Avoid exact title or near-duplicate semantic episode on the same day
            same_day = conn.execute(
                "SELECT id, title, embedding FROM episodes WHERE substr(created_at, 1, 10) = ?",
                (now[:10],),
            ).fetchall()
            for dup in same_day:
                if str(dup["title"]) == clean_title or _cosine(embed_blob, dup["embedding"]) >= 0.82:
                    return str(dup["id"])
            conn.execute(
                "INSERT INTO episodes(id, ts_start, ts_end, title, summary, entity_ids_json, keywords, embedding, created_at) "
                "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (ep_id, ts_start or now, ts_end or now, clean_title, clean_summary, ent_json, kw_str, embed_blob, now),
            )
            conn.execute(
                "INSERT INTO episodes_fts(episode_id, title, summary, keywords) VALUES(?, ?, ?, ?)",
                (ep_id, clean_title, clean_summary, kw_str),
            )
            return ep_id

    def _matched_entity_ids_unlocked(
        self,
        conn: sqlite3.Connection,
        *,
        texts: list[str],
        qq_ids: list[str],
    ) -> list[str]:
        matched: list[str] = []
        seen: set[str] = set()
        # 1. Direct QQ account binding match (resolves alt accounts deterministically!)
        for qid in qq_ids:
            q_norm = normalize_alias(f"qq:{qid}")
            if not q_norm:
                continue
            for r in conn.execute(
                "SELECT e.id FROM entities e JOIN aliases a ON a.entity_id = e.id "
                "WHERE a.alias_norm = ? AND e.status IN ('confirmed', 'locked')",
                (q_norm,),
            ).fetchall():
                eid = str(r["id"])
                if eid not in seen:
                    seen.add(eid)
                    matched.append(eid)
        # 2. Alias / canonical name mention match across texts
        haystack = normalize_alias(" ".join(t for t in texts if t))
        if haystack:
            rows = conn.execute(
                "SELECT e.id, a.alias_norm FROM entities e JOIN aliases a ON a.entity_id = e.id "
                "WHERE e.status IN ('confirmed', 'locked') AND a.alias_kind != 'qq_id' "
                "ORDER BY length(a.alias_norm) DESC, e.mentions DESC"
            ).fetchall()
            for r in rows:
                eid, an = str(r["id"]), str(r["alias_norm"])
                if eid in seen or not an:
                    continue
                if len(an) == 1:
                    if an.isascii() and re.search(rf"(?<![a-z0-9]){re.escape(an)}(?![a-z0-9])", haystack):
                        seen.add(eid)
                        matched.append(eid)
                elif an in haystack:
                    seen.add(eid)
                    matched.append(eid)
        return matched

    def render_prompt_context(
        self,
        user_text: str,
        *,
        sender_qq: object = "",
        mentioned_qqs: list[object] | tuple[object, ...] = (),
        recent_texts: list[str] | tuple[str, ...] = (),
        max_chars: int = 1600,
    ) -> str:
        """Deterministically inject matched people (with alt accounts/aliases) & group slang."""
        if not self.db_path.exists():
            return ""
        qqs = [str(sender_qq)] if sender_qq else []
        qqs.extend(str(q) for q in mentioned_qqs if q)
        texts = [user_text] + list(recent_texts)[-6:]

        with self._lock, self._connect() as conn:
            style_row = conn.execute(
                "SELECT value FROM distill_state WHERE key = 'group_style_profile'"
            ).fetchone()
            style_text = _clip(str(style_row["value"]) if style_row else "", 420)

            matched_ids = self._matched_entity_ids_unlocked(conn, texts=texts, qq_ids=qqs)
            # Also include top high-mention confirmed/locked slang (up to 6) for ambient awareness
            slang_rows = conn.execute(
                "SELECT id FROM entities WHERE kind = 'slang' AND status IN ('confirmed', 'locked') "
                "ORDER BY (status = 'locked') DESC, mentions DESC, updated_at DESC LIMIT 6"
            ).fetchall()
            for sr in slang_rows:
                sid = str(sr["id"])
                if sid not in matched_ids:
                    matched_ids.append(sid)

            sections: list[str] = []
            used = 0
            if style_text:
                style_block = f"【本群发言风格基线（仅作群风参考，保持你自身人设）】\n{style_text}"
                sections.append(style_block)
                used += len(style_block) + 2

            if matched_ids:
                lines: list[str] = ["【本群长期记忆图谱（人物/大小号/黑话，自动维护）】"]
                used += len(lines[0]) + 1
                for eid in matched_ids[:14]:
                    ent = conn.execute("SELECT * FROM entities WHERE id = ?", (eid,)).fetchone()
                    if not ent:
                        continue
                    alias_rows = conn.execute(
                        "SELECT alias, alias_kind FROM aliases WHERE entity_id = ? ORDER BY confidence DESC",
                        (eid,),
                    ).fetchall()
                    qq_list = [r["alias"][3:] for r in alias_rows if r["alias_kind"] == "qq_id" and r["alias"].startswith("qq:")]
                    nick_list = [
                        r["alias"] for r in alias_rows
                        if r["alias_kind"] != "qq_id" and normalize_alias(r["alias"]) != normalize_alias(ent["canonical_name"])
                    ][:6]
                    claims = conn.execute(
                        "SELECT object_text FROM claims WHERE subject_id = ? AND status IN ('confirmed', 'locked') "
                        "ORDER BY (status = 'locked') DESC, confidence DESC, updated_at DESC LIMIT 3",
                        (eid,),
                    ).fetchall()
                    kind_label = {"person": "人物", "slang": "黑话/梗", "event": "事件", "topic": "话题"}.get(ent["kind"], "记忆")
                    parts = [f"- [{kind_label}] {ent['canonical_name']}"]
                    if nick_list:
                        parts.append(f"（别名：{'/'.join(nick_list)}）")
                    if len(qq_list) >= 2:
                        parts.append(f"（大小号 QQ：{'/'.join(qq_list[:4])}）")
                    if ent["summary"]:
                        parts.append(f"：{ent['summary']}")
                    if claims:
                        parts.append("；" + "；".join(r["object_text"] for r in claims))
                    line = "".join(parts)
                    if used + len(line) + 1 > max_chars:
                        break
                    lines.append(line)
                    used += len(line) + 1
                if len(lines) > 1:
                    sections.append("\n".join(lines))
            return "\n\n".join(sections)

    def hybrid_recall(self, query: str, *, limit: int = 6) -> dict[str, Any]:
        """Graph alias expansion + FTS5 + dense vector cosine hybrid recall."""
        if not self.db_path.exists():
            return {"entities": [], "episodes": []}
        q = str(query or "").strip()
        if not q:
            return {"entities": [], "episodes": []}

        with self._lock, self._connect() as conn:
            qq_candidates = re.findall(r"(?<!\d)\d{5,12}(?!\d)", q)
            matched_ids = self._matched_entity_ids_unlocked(conn, texts=[q], qq_ids=qq_candidates)
            # Also match by substring on entity summary or claim text across query tokens
            q_norm = normalize_alias(q)
            raw_tokens = [normalize_alias(t) for t in re.split(r"[\s,，、/|；;]+", q)]
            tokens = [t for t in dict.fromkeys(([q_norm] if q_norm else []) + raw_tokens) if len(t) >= 2]
            for tok in tokens[:6]:
                if len(matched_ids) >= limit:
                    break
                for r in conn.execute(
                    "SELECT DISTINCT e.id FROM entities e "
                    "LEFT JOIN claims c ON c.subject_id = e.id AND c.status IN ('confirmed', 'locked') "
                    "WHERE e.status IN ('confirmed', 'locked') "
                    "AND (lower(e.canonical_name) LIKE ? OR lower(e.summary) LIKE ? OR lower(COALESCE(c.object_text, '')) LIKE ?) "
                    "ORDER BY e.mentions DESC LIMIT ?",
                    (f"%{tok}%", f"%{tok}%", f"%{tok}%", limit),
                ).fetchall():
                    if str(r["id"]) not in matched_ids:
                        matched_ids.append(str(r["id"]))
            if len(matched_ids) < limit and any(k in q for k in ("群友", "成员", "大家", "谁在", "城市", "坐标", "在哪", "地方", "学校", "工作")):
                for r in conn.execute(
                    "SELECT id FROM entities WHERE kind = 'person' AND status IN ('confirmed', 'locked') "
                    "AND (trim(summary) != '' OR EXISTS (SELECT 1 FROM claims c WHERE c.subject_id = entities.id AND c.status IN ('confirmed', 'locked'))) "
                    "ORDER BY mentions DESC, updated_at DESC LIMIT ?",
                    (max(limit, 8),),
                ).fetchall():
                    if str(r["id"]) not in matched_ids:
                        matched_ids.append(str(r["id"]))

            entities_out: list[dict[str, Any]] = []
            expanded_terms: list[str] = [q]
            for eid in matched_ids[:limit]:
                ent = conn.execute("SELECT * FROM entities WHERE id = ?", (eid,)).fetchone()
                if not ent:
                    continue
                aliases = [r["alias"] for r in conn.execute("SELECT alias FROM aliases WHERE entity_id = ?", (eid,)).fetchall()]
                claims = [
                    {"predicate": r["predicate"], "text": r["object_text"], "date": r["evidence_date"]}
                    for r in conn.execute(
                        "SELECT predicate, object_text, evidence_date FROM claims "
                        "WHERE subject_id = ? AND status IN ('confirmed', 'locked') "
                        "ORDER BY (status = 'locked') DESC, confidence DESC LIMIT 6",
                        (eid,),
                    ).fetchall()
                ]
                entities_out.append({
                    "id": eid,
                    "kind": ent["kind"],
                    "name": ent["canonical_name"],
                    "summary": ent["summary"],
                    "aliases": aliases[:10],
                    "claims": claims,
                })
                expanded_terms.append(ent["canonical_name"])
                expanded_terms.extend(a for a in aliases[:4] if not a.startswith("qq:"))

            # Hybrid episode search: FTS5 + dense vector cosine
            expanded_query = " ".join(expanded_terms)
            q_vec = _hash_embed(expanded_query)
            fts_scores: dict[str, float] = {}
            tokens = [t for t in re.findall(r"[a-z0-9\u4e00-\u9fff]{2,}", normalize_alias(expanded_query))][:8]
            if tokens:
                fts_expr = " OR ".join(f'"{t}"' for t in tokens)
                try:
                    for rank_idx, r in enumerate(conn.execute(
                        "SELECT episode_id FROM episodes_fts WHERE episodes_fts MATCH ? LIMIT 24",
                        (fts_expr,),
                    ).fetchall()):
                        fts_scores[str(r["episode_id"])] = 1.0 / (1.0 + rank_idx * 0.25)
                except sqlite3.OperationalError:
                    pass

            ep_rows = conn.execute(
                "SELECT id, ts_start, ts_end, title, summary, entity_ids_json, keywords, embedding, created_at "
                "FROM episodes ORDER BY created_at DESC LIMIT 200"
            ).fetchall()
            scored_eps: list[tuple[float, dict[str, Any]]] = []
            matched_set = set(matched_ids)
            for r in ep_rows:
                eid = str(r["id"])
                vec_sim = max(0.0, _cosine(q_vec, r["embedding"]))
                fts_sim = fts_scores.get(eid, 0.0)
                try:
                    ep_eids = set(json.loads(r["entity_ids_json"] or "[]"))
                except Exception:
                    ep_eids = set()
                ent_bonus = 0.35 if (matched_set and (ep_eids & matched_set)) else 0.0
                score = 0.50 * vec_sim + 0.35 * fts_sim + ent_bonus
                if score >= 0.16:
                    scored_eps.append((score, {
                        "id": eid,
                        "date": str(r["ts_start"] or r["created_at"])[:16],
                        "title": r["title"],
                        "summary": r["summary"],
                        "keywords": r["keywords"],
                        "score": round(score, 3),
                    }))
            scored_eps.sort(key=lambda pair: pair[0], reverse=True)
            return {
                "entities": entities_out,
                "episodes": [ep for _, ep in scored_eps[:limit]],
            }

    def pending_review_count(self) -> int:
        if not self.db_path.exists():
            return 0
        try:
            with self._lock, self._connect() as conn:
                row = conn.execute(
                    "SELECT COUNT(*) AS cnt FROM entities "
                    "WHERE status = 'needs_review' OR (status = 'candidate' AND confidence < 0.72)"
                ).fetchone()
                return int(row["cnt"]) if row else 0
        except Exception:
            return 0

    def export_graph(self) -> dict[str, Any]:
        if not self.db_path.exists():
            return {
                "entities": [], "edges": [], "episodes": [],
                "stats": {"people": 0, "slang": 0, "claims": 0, "episodes": 0, "candidates": 0, "needs_review": 0},
                "distill": {},
                "style": {"profile": "", "locked": False, "updated_at": "", "model": ""},
            }
        with self._lock, self._connect() as conn:
            ents = conn.execute(
                "SELECT * FROM entities WHERE status != 'archived' "
                "ORDER BY (status = 'locked') DESC, mentions DESC, updated_at DESC LIMIT 120"
            ).fetchall()
            entities_out: list[dict[str, Any]] = []
            edges_out: list[dict[str, Any]] = []
            people_cnt = slang_cnt = claim_cnt = cand_cnt = review_cnt = 0
            for e in ents:
                eid = str(e["id"])
                if e["kind"] == "person":
                    people_cnt += 1
                elif e["kind"] == "slang":
                    slang_cnt += 1
                if e["status"] == "candidate":
                    cand_cnt += 1
                elif e["status"] == "needs_review":
                    review_cnt += 1
                aliases = [
                    {"alias": r["alias"], "kind": r["alias_kind"], "source": r["source"]}
                    for r in conn.execute("SELECT alias, alias_kind, source FROM aliases WHERE entity_id = ?", (eid,)).fetchall()
                ]
                claims = [
                    {
                        "id": r["id"], "predicate": r["predicate"], "text": r["object_text"],
                        "object_entity_id": r["object_entity_id"], "status": r["status"],
                        "confidence": r["confidence"], "evidence_date": r["evidence_date"],
                    }
                    for r in conn.execute(
                        "SELECT * FROM claims WHERE subject_id = ? AND status != 'superseded' "
                        "ORDER BY (status = 'locked') DESC, confidence DESC, updated_at DESC LIMIT 12",
                        (eid,),
                    ).fetchall()
                ]
                claim_cnt += len(claims)
                for c in claims:
                    if c["object_entity_id"]:
                        edges_out.append({
                            "source": eid, "target": c["object_entity_id"],
                            "label": c["predicate"], "text": c["text"],
                        })
                entities_out.append({
                    "id": eid, "kind": e["kind"], "canonical_name": e["canonical_name"],
                    "summary": e["summary"], "status": e["status"],
                    "confidence": round(float(e["confidence"]), 2),
                    "mentions": int(e["mentions"]),
                    "last_seen": e["last_seen"],
                    "aliases": aliases, "claims": claims,
                })
            episodes_out = [
                {
                    "id": r["id"], "ts_start": r["ts_start"], "title": r["title"],
                    "summary": r["summary"], "keywords": r["keywords"], "created_at": r["created_at"],
                }
                for r in conn.execute(
                    "SELECT id, ts_start, title, summary, keywords, created_at FROM episodes ORDER BY created_at DESC LIMIT 30"
                ).fetchall()
            ]
            distill = {
                str(r["key"]): str(r["value"])
                for r in conn.execute("SELECT key, value FROM distill_state").fetchall()
            }
            return {
                "entities": entities_out,
                "edges": edges_out,
                "episodes": episodes_out,
                "stats": {
                    "people": people_cnt, "slang": slang_cnt,
                    "claims": claim_cnt, "episodes": len(episodes_out),
                    "candidates": cand_cnt, "needs_review": review_cnt,
                },
                "distill": distill,
                "style": {
                    "profile": distill.get("group_style_profile", ""),
                    "locked": distill.get("group_style_locked", "") == "1",
                    "updated_at": distill.get("group_style_at", ""),
                    "model": distill.get("group_style_model", ""),
                },
            }
