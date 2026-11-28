"""Process-local chat admission for a congested primary; stores no conversation data."""
from __future__ import annotations

from dataclasses import dataclass
import threading
import time


def congested(reason: str, status: object = None) -> bool:
    return reason in {"timeout", "network_error"} or (type(status) is int and status in {408, 503})


@dataclass(frozen=True)
class Lease:
    number: int
    epoch: int
    probe: bool


class Gate:
    def __init__(
        self,
        *,
        enabled: bool = False,
        max_inflight: int = 2,
        failures: int = 2,
        cooldown: float = 30,
        clock=time.monotonic,
    ):
        self.enabled = enabled
        self.max_inflight, self.threshold, self.cooldown = max_inflight, failures, cooldown
        self.clock = clock
        self._lock = threading.Lock()
        self._leases: dict[int, Lease] = {}
        self._number = self._epoch = self._failures = self._skips = 0
        self._until = 0.0
        self._probe = False
        self._recovering = False

    def acquire(self) -> tuple[Lease | None, str]:
        with self._lock:
            now = self.clock()
            if self._until and now >= self._until:
                self._until = 0.0
            reason = (
                "cooldown"
                if now < self._until
                else "recovery_probe"
                if self._probe or (self._recovering and self._leases)
                else "inflight"
                if len(self._leases) >= self.max_inflight
                else ""
            )
            if reason:
                self._skips += 1
                return None, reason
            self._number += 1
            lease = Lease(self._number, self._epoch, self._recovering)
            self._leases[lease.number] = lease
            self._probe = lease.probe
            return lease, ""

    def finish(self, lease: Lease, *, failed: bool | None) -> None:
        """None means local cancellation/unused reservation, not provider failure."""
        with self._lock:
            if self._leases.pop(lease.number, None) != lease:
                raise ValueError("unknown_model_admission")
            if lease.epoch != self._epoch:
                return  # Late successes cannot close a newer cooldown.
            if lease.probe:
                self._probe = False
            if failed is None:
                return
            self._failures = self._failures + 1 if failed else 0
            if failed and (lease.probe or self._failures >= self.threshold):
                self._epoch += 1
                self._until = self.clock() + self.cooldown if self.cooldown > 0 else 0.0
                self._probe = False
                self._recovering = self.cooldown > 0
            elif not failed:
                self._until = 0.0
                self._recovering = False

    def status(self) -> dict:
        with self._lock:
            return {
                "enabled": self.enabled,
                "active": len(self._leases),
                "max_inflight": self.max_inflight,
                "consecutive_failures": self._failures,
                "failure_threshold": self.threshold,
                "cooldown_seconds": self.cooldown,
                "cooldown_remaining_seconds": round(max(0.0, self._until - self.clock()), 3),
                "recovery_probe": self._probe,
                "skipped": self._skips,
            }
