"""One request's resource ledger. Reservations precede actual provider attempts."""
from __future__ import annotations

from dataclasses import dataclass
import threading
import time


@dataclass(frozen=True)
class Reservation:
    number: int
    owner: str
    tokens: int


class Budget:
    def __init__(self, deadline: float, *, tokens: int = 24576, attempts: int = 11,
                 tools: int = 24, clock=time.monotonic):
        self.deadline, self.limit = deadline, tokens
        self.attempt_limit, self.tool_limit = attempts, tools
        self.clock = clock
        self.used = self.attempts = self.tool_calls = self.estimated_calls = 0
        self.prompt_tokens = self.cached_tokens = 0
        self.child_used = 0
        self._pending: dict[int, Reservation] = {}
        self._lock = threading.RLock()

    @property
    def remaining_tokens(self) -> int:
        with self._lock:
            return max(0, self.limit - self.used - sum(r.tokens for r in self._pending.values()))

    def child_deadline(self) -> float | None:
        with self._lock:
            end = min(self.clock() + 45, self.deadline - 25)
            if (end - self.clock() <= .1 or self.remaining_tokens < 4160
                    or self.attempt_limit - self.attempts <= 2):
                return None
            return end

    def reserve(self, tokens: int, *, child: bool = False) -> Reservation | None:
        with self._lock:
            reserve = 4096 if child else 0
            if (self.clock() >= self.deadline - (25 if child else 0)
                    or self.attempts >= self.attempt_limit - (2 if child else 0)):
                return None
            amount = min(tokens, self.remaining_tokens - reserve)
            if child:
                amount = min(amount, 6144 - self.child_used - sum(
                    r.tokens for r in self._pending.values() if r.owner == "child"))
            if amount < 64:
                return None
            self.attempts += 1
            ticket = Reservation(self.attempts, "child" if child else "parent", amount)
            self._pending[ticket.number] = ticket
            return ticket

    def settle(self, ticket: Reservation, turn=None) -> int:
        with self._lock:
            if self._pending.pop(ticket.number, None) != ticket:
                raise ValueError("unknown_budget_reservation")
            diagnostics = turn.diagnostics if turn is not None else {}
            known = (turn is not None and (diagnostics.get("usage_reported") is True
                     or ("usage_reported" not in diagnostics and turn.output_tokens > 0)))
            amount = turn.output_tokens if known else ticket.tokens
            self.used += amount
            if ticket.owner == "child":
                self.child_used += amount
            self.estimated_calls += int(not known)
            for field, attr in (("prompt_tokens", "prompt_tokens"), ("cached_input_tokens", "cached_tokens")):
                value = diagnostics.get(field)
                if type(value) is int and value >= 0:
                    setattr(self, attr, getattr(self, attr) + value)
            return amount

    def take_tool(self, count: int = 1) -> bool:
        with self._lock:
            if self.tool_calls + count > self.tool_limit or self.clock() >= self.deadline:
                return False
            self.tool_calls += count
            return True

    def snapshot(self) -> dict:
        with self._lock:
            return {"ledger_scope": "request", "output_tokens": self.used, "child_output_tokens": self.child_used, "reserved_tokens": sum(r.tokens for r in self._pending.values()),
                    "model_attempts": self.attempts, "tool_calls": self.tool_calls,
                    "estimated_calls": self.estimated_calls, "reported_input_tokens": self.prompt_tokens,
                    "reported_cached_tokens": self.cached_tokens, "external_tool_cost": "unknown"}
