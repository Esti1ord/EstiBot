"""Opt-in local contentful reply traces, separate from passive runtime metrics."""
from __future__ import annotations

from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import re
import stat
import threading
from datetime import datetime

from . import log_retention


TEXT_REDACTIONS = [
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{8,}"),
    re.compile(r"(?i)\b(authorization\s*[:=]\s*)\S+"),
    re.compile(r"(?i)\b(cookie|set-cookie)\s*[:=]\s*[^\s]+"),
    re.compile(r"(?i)\b(access[_-]?token|api[_-]?key|secret|password|passwd|token)\s*[:=]\s*[^\s&]+"),
    re.compile(r"(?i)\b(qr|qrcode)\s*[:=]\s*[^\s]+"),
    re.compile(r"(?i)https?://\S*(?:qr|qrcode|login|token|cookie|ticket)\S*"),
    re.compile(r"\b[A-Za-z0-9_\-]{32,}\b"),
]


def redact_text(text: str) -> str:
    redacted = str(text or "")
    for pattern in TEXT_REDACTIONS:
        redacted = pattern.sub("[REDACTED]", redacted)
    return redacted


@dataclass(frozen=True, repr=False)
class Config:
    enabled: bool = False
    root: Path = Path("logs/reply_traces")
    max_file_bytes: int = 8 * 1024 * 1024
    backups: int = 3


HIDDEN_KEYS = {"reasoning_content", "reasoning", "chain_of_thought", "authorization", "headers",
               "cookie", "cookies", "api_key", "apikey", "access_token", "password", "secret", "environment"}
MAX_RECORD_BYTES = 512 * 1024


class Store:
    def __init__(self, config: Config = Config(), *, secrets=()):
        self.config = config
        self.secrets = tuple(s for s in secrets if type(s) is str and s)
        self.errors = 0
        self._lock = threading.RLock()

    def _clean(self, value, depth=0):
        if depth > 12:
            return "[depth omitted]"
        if type(value) is str:
            for secret in self.secrets:
                value = value.replace(secret, "[REDACTED]")
            value = redact_text(value)
            return value if len(value) <= 100000 else value[:100000] + "\n[trace text truncated]"
        if value is None or type(value) in {bool, int}:
            return value
        if type(value) is float:
            return value if math.isfinite(value) else None
        if type(value) in {list, tuple}:
            result = [self._clean(v, depth + 1) for v in value[:256]]
            if len(value) > 256:
                result.append({"trace_items_omitted": len(value) - 256})
            return result
        if type(value) is dict:
            if value.get("type") == "record":
                return {"type": "record", "data": {"file": "[audio omitted]"}}
            return {str(k)[:80]: self._clean(v, depth + 1) for k, v in list(value.items())[:128]
                    if str(k).lower() not in HIDDEN_KEYS}
        return "[unsupported value]"

    def _directory(self, group_id: int, *, create=False) -> Path:
        if type(group_id) is not int or not 0 < group_id < 10**15:
            raise ValueError("trace:group")
        root = self.config.root.absolute()
        if any(p.is_symlink() for p in (root, *root.parents)):
            raise ValueError("trace:path")
        directory = root / str(group_id)
        if directory.is_symlink():
            raise ValueError("trace:path")
        if create:
            root.mkdir(parents=True, exist_ok=True, mode=0o700)
            directory.mkdir(exist_ok=True, mode=0o700)
        return directory

    def _files(self, group_id: int, *, create=False) -> list[Path]:
        directory = self._directory(group_id, create=create)
        files = [directory / ("chain.jsonl" + (f".{i}" if i else ""))
                 for i in range(max(0, min(8, self.config.backups)) + 1)]
        for path in files:
            if path.is_symlink():
                raise ValueError("trace:path")
            if path.exists():
                info = path.stat()
                if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                    raise ValueError("trace:path")
        return files

    def write(self, group_id: int, trace_id: str, stage: str, data: dict) -> bool:
        if not self.config.enabled:
            return False
        if not re.fullmatch(r"[a-f0-9]{20}", str(trace_id)) or not re.fullmatch(r"[a-z_]{1,48}", stage):
            return False
        try:
            clean = self._clean(data)
            record = {"ts": datetime.now().astimezone().isoformat(timespec="milliseconds"), "trace_id": trace_id,
                      "group_id": group_id, "stage": stage, "data": clean}
            payload = json.dumps(record, ensure_ascii=False).encode()
            if len(payload) > MAX_RECORD_BYTES:
                record["data"] = {"trace_record_truncated": True, "original_bytes": len(payload),
                                  "preview": json.dumps(clean, ensure_ascii=False)[:100000]}
                payload = json.dumps(record, ensure_ascii=False).encode()
            with self._lock, log_retention.directory_lock(self._directory(group_id, create=True)):
                files = self._files(group_id, create=True)
                limit = max(MAX_RECORD_BYTES, min(64 * 1024 * 1024, self.config.max_file_bytes))
                if files[0].exists() and files[0].stat().st_size + len(payload) + 1 > limit:
                    for i in range(len(files) - 1, 0, -1):
                        if files[i - 1].exists():
                            os.replace(files[i - 1], files[i])
                    if len(files) == 1:
                        files[0].unlink()
                fd = os.open(files[0], os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, 0o600)
                with os.fdopen(fd, "ab") as stream:
                    os.fchmod(stream.fileno(), 0o600)
                    stream.write(payload + b"\n")
            return True
        except Exception:
            self.errors += 1
            return False

    def _records(self, group_id: int):
        # Bounded rolled files; one record is at most 512 KiB. Newest first.
        for path in self._files(group_id):
            if not path.exists():
                continue
            limit = max(MAX_RECORD_BYTES, min(64 * 1024 * 1024, self.config.max_file_bytes))
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
            with os.fdopen(fd, "rb") as stream:
                raw = stream.read(limit + 1)
            for line in reversed(raw.splitlines()):
                if len(line) > MAX_RECORD_BYTES:
                    continue
                try:
                    record = json.loads(line)
                except (ValueError, UnicodeError):
                    continue
                if type(record) is dict and record.get("group_id") == group_id:
                    yield record

    def recent(self, group_id: int, limit: int = 20) -> list[dict]:
        selected: dict[str, dict] = {}
        with self._lock:
            for record in self._records(group_id):
                ident = record.get("trace_id")
                if ident not in selected:
                    if len(selected) >= max(1, min(50, limit)):
                        continue
                    selected[ident] = {"trace_id": ident, "ts": record.get("ts"), "stage_count": 0,
                                       "status": "processing", "question": "", "message_id": ""}
                row = selected[ident]
                row["stage_count"] += 1
                data = record.get("data") or {}
                if record.get("stage") == "received":
                    row["question"] = str(data.get("text") or "")[:200]
                    row["message_id"] = str(data.get("message_id") or "")
                if record.get("stage") == "completed":
                    row["status"] = data.get("status", "unknown")
                elif record.get("stage") == "route" and data.get("route") == "ignored":
                    row["status"] = "ignored"
        return list(selected.values())

    def read(self, group_id: int, trace_id: str) -> dict:
        if not re.fullmatch(r"[a-f0-9]{20}", trace_id):
            raise ValueError("trace:id")
        with self._lock:
            events = [r for r in self._records(group_id) if r.get("trace_id") == trace_id][:256]
        events.reverse()
        stages = {r.get("stage") for r in events}
        return {"trace_id": trace_id, "events": events,
                "complete": "received" in stages and ("completed" in stages or any(
                    r.get("stage") == "route" and r.get("data", {}).get("route") == "ignored" for r in events)),
                "bounded_retention": True}

    def clear(self, group_id: int) -> None:
        with self._lock, log_retention.directory_lock(self._directory(group_id, create=True)):
            for path in self._files(group_id):
                path.unlink(missing_ok=True)

    def summary(self) -> dict:
        return {"enabled": self.config.enabled, "errors": self.errors, "contentful_local_only": True,
                "max_file_bytes": self.config.max_file_bytes, "backups": self.config.backups,
                "hidden_reasoning_recorded": False, "extra_model_calls": False}
