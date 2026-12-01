"""Bounded OneBot v11 reverse WebSocket transport; no message logging."""
from __future__ import annotations

import asyncio
import json
import secrets
import time
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable

from fastapi import WebSocket, WebSocketDisconnect

from .app_helpers import request_is_authorized


def failed(reason: str) -> dict[str, Any]:
    return {"status": "failed", "retcode": -1, "error": reason}


@dataclass
class Session:
    socket: WebSocket
    pending: dict[str, asyncio.Future] = field(default_factory=dict)
    events: asyncio.Queue = field(default_factory=lambda: asyncio.Queue(maxsize=128))
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    online: bool = False
    connected_at: float = field(default_factory=time.monotonic)
    status_at: float | None = None
    heartbeat_timeout_seconds: float = 90


class ReverseOneBot:
    def __init__(self) -> None:
        self.session: Session | None = None
        self.event_errors = 0
        self.on_status: Callable[[dict[str, Any]], None] | None = None

    def status(self) -> dict[str, Any]:
        session = self.session
        age = max(0., time.monotonic() - session.status_at) if session and session.status_at is not None else None
        waiting_age = max(0., time.monotonic() - session.connected_at) if session else 0.
        stale = bool(session and (age if age is not None else waiting_age) > session.heartbeat_timeout_seconds)
        return {"connected": session is not None,
                "online": bool(session and session.online and not stale),
                "online_confirmed": bool(session and session.status_at is not None),
                "heartbeat_stale": stale,
                "heartbeat_age_seconds": age,
                "pending_calls": len(session.pending) if session else 0,
                "event_errors": self.event_errors}

    def _notify_status(self) -> None:
        if self.on_status is not None:
            try:
                self.on_status(self.status())
            except Exception:
                # Observability must never interrupt receiving messages.
                pass

    async def call(self, action: str, params: dict[str, Any], timeout: float = 30) -> dict[str, Any]:
        session = self.session
        if session is None:
            return failed("onebot_disconnected")
        if len(session.pending) >= 64:
            return failed("onebot_busy")
        echo = secrets.token_hex(16)
        future = asyncio.get_running_loop().create_future()
        session.pending[echo] = future
        try:
            async with asyncio.timeout(timeout):
                async with session.lock:
                    await session.socket.send_json({"action": action, "params": params, "echo": echo})
                return await future
        except TimeoutError:
            return failed("onebot_timeout")
        except (WebSocketDisconnect, RuntimeError, OSError):
            return failed("onebot_disconnected")
        finally:
            session.pending.pop(echo, None)
            if not future.done():
                future.cancel()

    async def serve(self, socket: WebSocket, *, token: str, bot_id: str,
                    enabled: bool, on_event: Callable[[dict], Awaitable[Any]]) -> None:
        # This host-bound app is not an isolated compose network: require auth.
        if (not enabled or not token or not bot_id
                or not request_is_authorized(socket.headers, token)
                or socket.headers.get("x-self-id") != bot_id):
            await socket.close(code=1008)
            return
        await socket.accept()
        previous = self.session
        session = Session(socket)
        self.session = session
        self._notify_status()
        if previous:
            try:
                await previous.socket.close(code=1012)
            except (RuntimeError, OSError):
                pass

        async def consume() -> None:
            while True:
                event = await session.events.get()
                try:
                    async with asyncio.timeout(120):
                        await on_event(event)
                except Exception:
                    # Existing owner logs its own bounded diagnostics. Never
                    # expose payload/exception text from this transport.
                    self.event_errors += 1
                finally:
                    session.events.task_done()

        worker = asyncio.create_task(consume())
        try:
            while True:
                raw = await socket.receive_text()
                if len(raw) > 2_000_000:
                    await socket.close(code=1009)
                    break
                try:
                    packet = json.loads(raw)
                except ValueError:
                    await socket.close(code=1003)
                    break
                if type(packet) is not dict:
                    continue
                echo = packet.get("echo")
                if type(echo) is str and echo in session.pending and "retcode" in packet:
                    future = session.pending[echo]
                    if not future.done():
                        future.set_result(packet)
                    continue
                if str(packet.get("self_id", "")) != bot_id:
                    continue
                if packet.get("post_type") == "meta_event":
                    status = packet.get("status")
                    if type(status) is dict and type(status.get("online")) is bool:
                        session.online = status["online"]
                        session.status_at = time.monotonic()
                        interval = packet.get("interval")
                        if type(interval) in (int, float) and 0 < interval <= 300_000:
                            session.heartbeat_timeout_seconds = max(90., interval / 1000 * 3)
                        if self.session is session:
                            self._notify_status()
                    continue
                if packet.get("post_type") not in {"message", "notice", "request"}:
                    continue
                try:
                    session.events.put_nowait(packet)
                except asyncio.QueueFull:
                    await socket.close(code=1013)
                    break
        except (WebSocketDisconnect, RuntimeError, OSError):
            pass
        finally:
            if self.session is session:
                self.session = None
                self._notify_status()
            for future in session.pending.values():
                if not future.done():
                    future.set_result(failed("onebot_disconnected"))
            worker.cancel()
            await asyncio.gather(worker, return_exceptions=True)
