"""Assertion storage mixed into the existing per-group fact database owner."""
from __future__ import annotations

from . import source_lifetime

import json
import re
import time

from . import memory_assertions as contract

TABLE_COLUMNS = {
    "memory_assertions": ("id", "subject_key", "predicate", "body", "status", "recorded_at"),
    "assertion_dependencies": ("conclusion", "premise"),
    "assertion_predicates": ("name", "body"),
    "assertion_rules": ("id", "body"),
    "assertion_tombstones": ("target", "created_at"),
    "memory_jobs": ("name", "checkpoint", "completed_day", "updated_at"),
}
SCHEMA_SQL = (
    "CREATE TABLE memory_assertions (id TEXT PRIMARY KEY, subject_key TEXT NOT NULL, predicate TEXT NOT NULL, "
    "body TEXT NOT NULL, status TEXT NOT NULL, recorded_at REAL NOT NULL) WITHOUT ROWID",
    "CREATE TABLE assertion_dependencies (conclusion TEXT NOT NULL REFERENCES memory_assertions(id), "
    "premise TEXT NOT NULL REFERENCES memory_assertions(id), PRIMARY KEY(conclusion,premise)) WITHOUT ROWID",
    "CREATE TABLE assertion_predicates (name TEXT PRIMARY KEY, body TEXT NOT NULL) WITHOUT ROWID",
    "CREATE TABLE assertion_rules (id TEXT PRIMARY KEY, body TEXT NOT NULL) WITHOUT ROWID",
    "CREATE TABLE assertion_tombstones (target TEXT PRIMARY KEY, created_at REAL NOT NULL) WITHOUT ROWID",
    "CREATE TABLE memory_jobs (name TEXT PRIMARY KEY, checkpoint TEXT NOT NULL, completed_day TEXT NOT NULL, "
    "updated_at REAL NOT NULL) WITHOUT ROWID",
    "CREATE INDEX assertion_subject_idx ON memory_assertions(subject_key,predicate,status)",
)
MAX_ASSERTIONS = 50_000


def invalidate(connection, ids, status="retracted", *, forget=False, now=None):
    """Traverse dependencies once, including all descendants, inside caller transaction."""
    pending, visited = list(ids), set()
    while pending:
        aid = pending.pop()
        if aid in visited:
            continue
        visited.add(aid)
        pending.extend(row[0] for row in connection.execute(
            "SELECT conclusion FROM assertion_dependencies WHERE premise=?", (aid,)))
        row = connection.execute("SELECT body FROM memory_assertions WHERE id=?", (aid,)).fetchone()
        if row is None:
            continue
        a = json.loads(row[0])
        if a.get("status") == "deleted":
            continue
        a["status"] = "deleted" if forget else status
        if forget:
            # Only the irreversible semantic fingerprint survives deletion.
            connection.execute("INSERT OR IGNORE INTO assertion_tombstones VALUES (?,?)",
                               (aid, time.time() if now is None else now))
            if "subject" in a:
                connection.execute("INSERT OR IGNORE INTO assertion_tombstones VALUES (?,?)",
                                   ("claim:" + contract.claim_fingerprint(a), time.time() if now is None else now))
            a = {"id": aid, "status": "deleted"}
        connection.execute("UPDATE memory_assertions SET body=?,status=? WHERE id=?",
                           (contract.encode(a), a["status"], aid))
    return visited


class AssertionRepositoryMixin:
    def organization_recovery(self, day):
        c = self._open_read_only()
        try:
            row = c.execute("SELECT checkpoint FROM index_state WHERE source='organization-recovery'").fetchone()
            state = json.loads(row[0]) if row else {}
            if state.get("day") == day:
                return {"limit": max(1, min(64, int(state.get("limit", 64)))), "blocked": state.get("blocked", "")}
            return {"limit": 64, "blocked": ""}
        finally:
            c.close()

    def record_organization_failure(self, day, limit, fingerprint, *, now):
        # Persist bisection so a restart cannot rerun the same oversized batch.
        with self._write_lock:
            c = self._open_write()
            try:
                row = c.execute("SELECT checkpoint FROM index_state WHERE source='organization-recovery'").fetchone()
                old = json.loads(row[0]) if row else {}
                failures = old.get("failures", 0) + 1 if old.get("day") == day and old.get("fingerprint") == fingerprint else 1
                state = {"day": day, "limit": max(1, limit // 2), "fingerprint": fingerprint, "failures": failures,
                         "blocked": fingerprint if limit == 1 and failures >= 2 else ""}
                c.execute("INSERT INTO index_state VALUES ('organization-recovery',?,'batch-v1',?) ON CONFLICT(source) DO UPDATE SET "
                          "checkpoint=excluded.checkpoint,updated_at=excluded.updated_at", (contract.encode(state), now))
                c.commit()
            finally:
                c.close()

    def assertion_subject_for_label(self, label):
        from .speaker_identity import account_label
        if not self.database_path.is_file():
            return ""
        c = self._open_read_only()
        try:
            for alias, canonical in c.execute("SELECT source,checkpoint FROM index_state WHERE source LIKE 'assertion-speaker:%'"):
                if account_label(canonical) == label:
                    return alias[len("assertion-speaker:"):]
            return ""
        finally:
            c.close()

    def reserve_organization_call(self, day, limit, *, now=None):
        """Reserve before paid work, so crashes cannot reset the daily fuse."""
        now = time.time() if now is None else now
        with self._write_lock:
            c = self._open_write()
            try:
                c.execute("BEGIN IMMEDIATE")
                row = c.execute("SELECT checkpoint,completed_day FROM memory_jobs WHERE name='attempt'").fetchone()
                calls = int(row[0]) if row and row[1] == day else 0
                if calls >= limit:
                    c.execute("ROLLBACK")
                    return 0
                calls += 1
                c.execute("INSERT INTO memory_jobs VALUES ('attempt',?,?,?) ON CONFLICT(name) DO UPDATE SET "
                          "checkpoint=excluded.checkpoint,completed_day=excluded.completed_day,updated_at=excluded.updated_at",
                          (str(calls), day, now))
                c.execute("COMMIT")
                return calls
            except BaseException:
                if c.in_transaction:
                    c.execute("ROLLBACK")
                raise
            finally:
                c.close()

    def organization_attempt(self, day):
        c = self._open_read_only()
        try:
            row = c.execute("SELECT checkpoint,completed_day,updated_at FROM memory_jobs WHERE name='attempt'").fetchone()
            return {"calls": int(row[0]), "updated_at": row[2]} if row and row[1] == day else {"calls": 0, "updated_at": 0}
        finally:
            c.close()

    def organization_legacy_checkpoint(self):
        c = self._open_read_only()
        try:
            row = c.execute("SELECT checkpoint FROM memory_jobs WHERE name='legacy'").fetchone()
            return row[0] if row else ""
        finally:
            c.close()

    def initialize_assertions(self):
        with self._write_lock:
            c = self._open_write()
            c.close()

    def organization_state(self):
        if not self.database_path.is_file():
            return {"checkpoint": "", "completed_day": "", "updated_at": 0}
        c = self._open_read_only()
        try:
            if int(c.execute("PRAGMA user_version").fetchone()[0]) < 2:
                return {"checkpoint": "", "completed_day": "", "updated_at": 0}
            row = c.execute("SELECT checkpoint,completed_day,updated_at FROM memory_jobs WHERE name='daily'").fetchone()
            return dict(row) if row else {"checkpoint": "", "completed_day": "", "updated_at": 0}
        finally:
            c.close()

    def assertion_catalog(self):
        c = self._open_read_only()
        try:
            return {"predicates": [json.loads(r[0]) for r in c.execute("SELECT body FROM assertion_predicates")],
                    "rules": [json.loads(r[0]) for r in c.execute("SELECT body FROM assertion_rules")]}
        finally:
            c.close()

    def legacy_assertion_sources(self, limit=32, *, checkpoint="", root_aliases=None):
        """Retain old extraction nature; no made-up quotations or event dates."""
        c = self._open_read_only()
        try:
            result = []
            aliases = {r[0][len("assertion-turn:"):]: r[1] for r in c.execute(
                "SELECT source,checkpoint FROM index_state WHERE source LIKE 'assertion-turn:%'")}
            aliases.update(root_aliases or {})
            after = json.loads(checkpoint) if checkpoint else {"at": 0, "key": ""}
            for r in c.execute("SELECT * FROM facts WHERE lifecycle NOT IN ('deleted','disabled','superseded') "
                               "AND (last_seen>? OR (last_seen=? AND fact_key>?)) "
                               "ORDER BY last_seen,fact_key LIMIT ?", (after["at"], after["at"], after["key"], limit)):
                refs = c.execute("SELECT source_turn_key,speaker_key,observed_at FROM fact_observations "
                                 "WHERE fact_key=? AND status='active' ORDER BY observed_at", (r["fact_key"],)).fetchall()
                if not refs:
                    continue
                subject_type = "account" if c.execute(
                    "SELECT 1 FROM fact_observations WHERE speaker_key=? LIMIT 1", (r["subject_key"],)).fetchone() else (
                        "group" if r["subject_text"] == "本群" else "person")
                result.append({"source": "legacy:" + r["fact_key"], "nature": "legacy_summary",
                    "legacy_fact": r["fact_key"], "author": refs[-1]["speaker_key"],
                    "subject": {"type": subject_type, "id": r["subject_key"], "label": r["subject_text"]},
                    "text": r["subject_text"] + " " + r["predicate"] + " " + r["canonical_object"],
                    "stored_confidence": r["confidence"], "lifecycle": r["lifecycle"],
                    "active_conflicts": r["active_conflicts"],
                    "checkpoint": contract.encode({"at": r["last_seen"], "key": r["fact_key"]}),
                    "observed_at": refs[-1]["observed_at"],
                    "roots_complete": all(v["source_turn_key"] in aliases for v in refs),
                    "roots": list(dict.fromkeys(aliases.get(v["source_turn_key"], v["source_turn_key"]) for v in refs))})
            return result
        finally:
            c.close()

    @source_lifetime.invalidates
    def commit_organization(self, batch, sources, *, group_id, checkpoint, completed_day="", now=None, expected_checkpoint=None,
                            legacy_checkpoint=None, expected_legacy_checkpoint=None, commit_allowed=lambda: True):
        """Validated output and durable archive watermark commit as one transaction."""
        now = time.time() if now is None else now
        if type(group_id) is not int or group_id <= 0 or self.database_path.parent.name != str(group_id):
            raise ValueError("group mismatch")
        # Revalidate callers as well as model JSON, including duplicate local IDs.
        batch = contract.parse_batch(contract.encode(batch))
        source_map = {s["source"]: s for s in sources}
        with self._write_lock:
            c = self._open_write()
            try:
                c.execute("BEGIN IMMEDIATE")
                previous = c.execute("SELECT checkpoint FROM memory_jobs WHERE name='daily'").fetchone()
                if expected_checkpoint is not None and (previous[0] if previous else "") != expected_checkpoint:
                    raise ValueError("organization input is stale")
                previous_legacy = c.execute("SELECT checkpoint FROM memory_jobs WHERE name='legacy'").fetchone()
                if expected_legacy_checkpoint is not None and (previous_legacy[0] if previous_legacy else "") != expected_legacy_checkpoint:
                    raise ValueError("legacy input is stale")
                for source in sources:
                    if source["nature"] != "message":
                        continue
                    bindings = [("assertion-turn:" + old, source["roots"][0]) for old in source.get("legacy_roots", [])]
                    if source.get("history_author"):
                        bindings.append(("assertion-speaker:" + source["author"], source["history_author"]))
                    for alias, canonical in bindings:
                        previous_alias = c.execute("SELECT checkpoint FROM index_state WHERE source=?", (alias,)).fetchone()
                        if previous_alias and previous_alias[0] != canonical:
                            raise ValueError("identity alias changed")
                        c.execute("INSERT OR IGNORE INTO index_state VALUES (?,?,'assertion-identity-v1',?)", (alias, canonical, now))
                predicates = {r[0]: json.loads(r[1]) for r in c.execute("SELECT name,body FROM assertion_predicates")}
                rules = {r[0]: json.loads(r[1]) for r in c.execute("SELECT id,body FROM assertion_rules")}
                for values, catalog, table, column in ((batch["predicates"], predicates, "assertion_predicates", "name"),
                                                       (batch["rules"], rules, "assertion_rules", "id")):
                    for v in values:
                        name = v[column]
                        if name in catalog and catalog[name] != v:
                            raise ValueError("registry definition conflict")
                        catalog[name] = v
                        c.execute(f"INSERT OR IGNORE INTO {table} VALUES (?,?)", (name, contract.encode(v)))
                known = {r[0]: json.loads(r[1]) for r in c.execute("SELECT id,body FROM memory_assertions WHERE status='active'")}
                deleted_subjects = {r[0] for r in c.execute("SELECT target FROM assertion_tombstones WHERE target LIKE 'subject:%'")}
                local = {}
                skipped = set()
                stored = 0
                for proposed in batch["assertions"]:
                    a = json.loads(contract.encode(proposed))
                    p = predicates.get(a["predicate"])
                    if not p or a["subject"]["type"] not in p["subject_types"] or a["object"]["type"] not in p["object_types"]:
                        raise ValueError("predicate type mismatch")
                    if "subject:" + a["subject"]["id"] in deleted_subjects:
                        skipped.add(proposed["id"])
                        continue
                    evidence = []
                    for e in a["evidence"]:
                        s = source_map.get(e["source"])
                        if not s:
                            raise ValueError("unknown evidence")
                        if s["nature"] == "message":
                            if e["quote"] is None or e["quote"] not in s["text"]:
                                raise ValueError("unverified quote")
                        elif e["quote"] is not None:
                            raise ValueError("summary is not original quote")
                        evidence.append({"source": s["source"], "quote": e["quote"], "author": s["author"],
                                         "nature": s["nature"], "observed_at": s["observed_at"],
                                         "roots": s["roots"], "legacy_fact": s.get("legacy_fact"),
                                         "message_id": s.get("message_id")})
                    if a["subject"]["type"] == "account" or a["object"]["type"] == "account":
                        accounts = {s["author"] for s in sources} | {s["subject"]["id"] for s in sources if "subject" in s}
                        accounts |= {v["subject"]["id"] for v in known.values() if v["subject"]["type"] == "account"}
                        for value in (a["subject"], a["object"]):
                            if value["type"] == "account" and value["id"] not in accounts:
                                raise ValueError("unbound account")
                    premises = [local.get(v, v) for v in a["premises"]]
                    if any(v in skipped for v in a["premises"]):
                        skipped.add(proposed["id"])
                        continue
                    if any(v not in known for v in premises):
                        raise ValueError("unknown or cyclic premise")
                    roots = {r for e in evidence for r in e["roots"]}
                    supported_at = max((e["observed_at"] for e in evidence), default=0)
                    if a["kind"] != "asserted":
                        rule = rules.get(a["rule_id"])
                        if not rule or (a["kind"] == "derived" and rule["assumptions"]):
                            raise ValueError("assumptions require hypothesis")
                        a["confidence"]["score"] = min(a["confidence"]["score"], *(known[v]["confidence"]["score"] for v in premises))
                        if a["kind"] == "hypothesis":
                            a["confidence"]["score"] = min(a["confidence"]["score"], 0.75)
                        for v in premises:
                            roots.update(known[v]["roots"])
                        supported_at = min(known[v]["supported_at"] for v in premises)
                        # An inference cannot give unknown-time premises a new current timestamp.
                        vt = a["valid_time"]
                        for v in premises:
                            pv = known[v]["valid_time"]
                            if pv["type"] == "unknown" and vt["type"] != "unknown":
                                raise ValueError("inference invents time")
                            if pv["type"] in {"instant", "interval"} and vt["type"] != "unknown":
                                for field in ("start", "end"):
                                    if pv[field] is not None and (vt[field] is None or
                                        (field == "start" and contract.timestamp(vt[field]) < contract.timestamp(pv[field])) or
                                        (field == "end" and contract.timestamp(vt[field]) > contract.timestamp(pv[field]))):
                                        raise ValueError("inference exceeds premise time")
                    aid = contract.key(group_id, a["subject"]["id"], a["predicate"], a["object"]["id"],
                                       a["polarity"], a["valid_time"], a["place"], a["kind"], premises, a["rule_id"])
                    if c.execute("SELECT 1 FROM assertion_tombstones WHERE target IN (?,?)",
                                 (aid, "claim:" + contract.claim_fingerprint(a))).fetchone():
                        skipped.add(proposed["id"])
                        continue
                    inactive = c.execute("SELECT status FROM memory_assertions WHERE id=?", (aid,)).fetchone()
                    if inactive and inactive[0] != "active":
                        skipped.add(proposed["id"])
                        continue
                    old = known.get(aid)
                    if old:
                        evidence = list({contract.encode(e): e for e in old["evidence"] + evidence}.values())
                        roots.update(old["roots"])
                        supported_at = max(supported_at, old["supported_at"])
                        # Rereading the same evidence cannot strengthen an assertion.
                        if roots == set(old["roots"]):
                            a["confidence"] = old["confidence"]
                    a.update(id=aid, group_id=group_id, evidence=evidence, premises=premises,
                             roots=sorted(roots), supported_at=supported_at,
                             recorded_at=old["recorded_at"] if old else now, status="active")
                    a["legacy_refs"] = sorted({e["legacy_fact"] for e in evidence if e.get("legacy_fact")} |
                                              {r for p in premises for r in known[p].get("legacy_refs", [])})
                    targets = a.pop("supersedes")
                    if targets:
                        if not evidence or not any(e["source"] in source_map and e["nature"] == "message" for e in evidence):
                            raise ValueError("correction requires new message evidence")
                        for target in targets:
                            if target not in known or target == aid:
                                raise ValueError("invalid correction target")
                            if known[target]["subject"]["id"] != a["subject"]["id"] or known[target]["predicate"] != a["predicate"]:
                                raise ValueError("correction subject mismatch")
                            previous_quotes = {(e["source"], e["quote"]) for e in known[target]["evidence"]}
                            if not any((e["source"], e["quote"]) not in previous_quotes and e["nature"] == "message" for e in evidence):
                                raise ValueError("correction repeats old evidence")
                        removed = invalidate(c, targets, "superseded")
                        if set(premises) & removed:
                            raise ValueError("correction depends on invalidated premise")
                        for target in removed:
                            known.pop(target, None)
                    c.execute("INSERT INTO memory_assertions VALUES (?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET "
                              "body=excluded.body,status=excluded.status", (aid, a["subject"]["id"], a["predicate"],
                               contract.encode(a), "active", a["recorded_at"]))
                    for premise in premises:
                        c.execute("INSERT OR IGNORE INTO assertion_dependencies VALUES (?,?)", (aid, premise))
                    local[proposed["id"]] = aid
                    known[aid] = a
                    stored += 1
                if batch["retractions"]:
                    for item in batch["retractions"]:
                        target = item["id"]
                        if target not in known:
                            raise ValueError("invalid retraction target")
                        old_quotes = {(e["source"], e["quote"]) for e in known[target]["evidence"]}
                        proof = []
                        for e in item["evidence"]:
                            s = source_map.get(e["source"])
                            if not s or s["nature"] != "message" or e["quote"] not in s["text"]:
                                raise ValueError("unverified retraction")
                            proof.append({**e, "author": s["author"], "observed_at": s["observed_at"]})
                        if not any((e["source"], e["quote"]) not in old_quotes for e in proof):
                            raise ValueError("retraction repeats old evidence")
                        invalidate(c, [target])
                        body = json.loads(c.execute("SELECT body FROM memory_assertions WHERE id=?", (target,)).fetchone()[0])
                        body["retraction"] = {"reason": item["reason"], "evidence": proof, "recorded_at": now}
                        c.execute("UPDATE memory_assertions SET body=? WHERE id=?", (contract.encode(body), target))
                if c.execute("SELECT COUNT(*) FROM memory_assertions").fetchone()[0] > MAX_ASSERTIONS:
                    raise ValueError("assertion capacity reached")
                c.execute("INSERT INTO memory_jobs VALUES ('daily',?,?,?) ON CONFLICT(name) DO UPDATE SET "
                          "checkpoint=excluded.checkpoint,completed_day=excluded.completed_day,updated_at=excluded.updated_at",
                          (checkpoint, completed_day, now))
                if legacy_checkpoint is not None:
                    c.execute("INSERT INTO memory_jobs VALUES ('legacy',?,'',?) ON CONFLICT(name) DO UPDATE SET "
                              "checkpoint=excluded.checkpoint,updated_at=excluded.updated_at", (legacy_checkpoint, now))
                if not commit_allowed():
                    raise ValueError("organization stopped")
                c.execute("COMMIT")
                return stored
            except BaseException:
                if c.in_transaction:
                    c.execute("ROLLBACK")
                raise
            finally:
                c.close()

    def query_assertions(self, *, query="", subject="", predicate="", after=None, before=None,
                         include_inactive=False, limit=12, now=None, excluded=frozenset(), participant_keys=()):
        from .background_facts_repository import lexical_tokens
        if not self.database_path.is_file():
            return []
        c = self._open_read_only()
        try:
            if int(c.execute("PRAGMA user_version").fetchone()[0]) < 2:
                return []
            predicates = {r[0]: json.loads(r[1]) for r in c.execute("SELECT name,body FROM assertion_predicates")}
            tokens = set(lexical_tokens(query))
            # A shared Han character is not an entity match. Keep single Han
            # terms only when explicitly queried on their own; other recall
            # owners retain their existing tokenizer and ranking.
            single_terms = set(re.findall(r"(?<![\u3400-\u9fff])[\u3400-\u9fff](?![\u3400-\u9fff])", query))
            tokens = {t for t in tokens if not re.fullmatch(r"[\u3400-\u9fff]", t) or t in single_terms}
            scored = []
            rows = c.execute("SELECT * FROM memory_assertions WHERE (?='' OR subject_key=?) AND (?='' OR predicate=?)",
                             (subject, subject, predicate, predicate))
            for row in rows:
                if row["status"] == "deleted" or (not include_inactive and row["status"] != "active"):
                    continue
                a = json.loads(row["body"])
                if set(a["roots"]) & excluded:
                    continue
                # Honor deletion/disable of pre-existing facts at every read.
                legacy = a.get("legacy_refs", [])
                if any(not c.execute("SELECT 1 FROM facts WHERE fact_key=? AND lifecycle NOT IN ('deleted','disabled')", (v,)).fetchone() for v in legacy):
                    continue
                start, end = a["valid_time"]["start"], a["valid_time"]["end"]
                if after is not None or before is not None:
                    if a["valid_time"]["type"] == "unknown":
                        continue
                    if after is not None and end is not None and contract.timestamp(end) < after:
                        continue
                    if before is not None and start is not None and contract.timestamp(start) > before:
                        continue
                haystack = contract.encode({k: a[k] for k in ("id", "subject", "predicate", "object", "place", "valid_time")})
                overlap = len(tokens & set(lexical_tokens(haystack)))
                participant = a["subject"]["id"] in participant_keys or a["object"]["id"] in participant_keys
                if query and not overlap and not participant:
                    continue
                a["retrieval_priority"] = contract.priority(a, predicates[a["predicate"]]["half_life_days"],
                                                            time.time() if now is None else now)
                scored.append((overlap + .5 * participant, a["retrieval_priority"], a["supported_at"], a))
            scored.sort(key=lambda v: v[:3], reverse=True)
            selected = [v[3] for v in scored[:max(1, min(64, limit))]]
            from .speaker_identity import account_label
            for a in selected:
                binding = c.execute("SELECT checkpoint FROM index_state WHERE source=?", ("assertion-speaker:" + a["subject"]["id"],)).fetchone()
                if binding:
                    a["history_account"] = account_label(binding[0])
            return selected
        finally:
            c.close()

    @source_lifetime.invalidates
    def delete_assertions(self, ids=(), *, subject="", now=None):
        with self._write_lock:
            c = self._open_write()
            try:
                c.execute("BEGIN IMMEDIATE")
                if subject:
                    c.execute("INSERT OR IGNORE INTO assertion_tombstones VALUES (?,?)", ("subject:" + subject, time.time() if now is None else now))
                    ids = [r[0] for r in c.execute("SELECT id FROM memory_assertions WHERE subject_key=?", (subject,))]
                result = invalidate(c, ids, forget=True, now=now)
                c.execute("COMMIT")
                return len(result)
            except BaseException:
                if c.in_transaction:
                    c.execute("ROLLBACK")
                raise
            finally:
                c.close()
