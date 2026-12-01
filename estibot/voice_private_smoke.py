"""Operator-only private playback probe over the existing OneBot connection."""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request

from . import app_helpers, outbound, voice_output

SAMPLES = ("short", "numbers", "japanese", "zh_ja")


class Probe:
    def __init__(self, root: Path, transport):
        self.root = root
        self.transport = transport
        self.lock = asyncio.Lock()

    def peer(self) -> int | None:
        try:
            config = json.loads((self.root / "private-smoke.json").read_text())
            peer = config["user_id"]
            if set(config) == {"user_id"} and type(peer) is int and 0 < peer < 10**15:
                return peer
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return None

    def audio(self, sample: str) -> voice_output.Audio:
        try:
            with (self.root / "smoke" / (sample + ".wav")).open("rb") as source:
                return voice_output.validate_wav(source.read(voice_output.MAX_AUDIO_BYTES + 1))
        except OSError:
            return voice_output.Audio("missing")

    def status(self) -> dict:
        return {
            "configured": self.peer() is not None,
            "online": bool(self.transport.status().get("online")),
            "samples": {name: self.audio(name).status for name in SAMPLES},
            "attempted": {name: (self.root / ("private-" + name + ".json")).exists()
                          for name in SAMPLES},
        }

    @staticmethod
    def save(path: Path, state: dict, *, exclusive: bool = False) -> None:
        flags = os.O_WRONLY | os.O_CREAT | (os.O_EXCL if exclusive else os.O_TRUNC)
        with os.fdopen(os.open(path, flags, 0o600), "w") as stream:
            json.dump(state, stream)
            stream.flush()
            os.fsync(stream.fileno())

    async def run(self, action: str, sample: str) -> dict:
        if action not in {"send", "recall"} or sample not in SAMPLES:
            return {"status": "invalid_request"}
        async with self.lock:
            peer = self.peer()
            if peer is None:
                return {"status": "disabled"}
            if not self.transport.status().get("online"):
                return {"status": "offline"}
            receipt = self.root / ("private-" + sample + ".json")
            if action == "send":
                audio = self.audio(sample)
                if audio.status != "ok":
                    return {"status": "audio_unavailable"}
                state = {"status": "uncertain", "user_id": peer}
                try:
                    # Persist before dispatch; interruption cannot cause an automatic resend.
                    self.save(receipt, state, exclusive=True)
                except FileExistsError:
                    return {"status": "already_attempted"}
                result = await self.transport.call("send_private_msg", {
                    "user_id": peer, "message": audio.segments(),
                })
                data = result.get("data") if isinstance(result, dict) else None
                message_id = data.get("message_id") if isinstance(data, dict) else None
                if (isinstance(result, dict) and outbound.send_group_msg_succeeded(result)
                        and type(message_id) is int and message_id != 0):
                    state.update(status="sent", message_id=message_id)
                elif outbound.definitely_rejected(result):
                    state["status"] = "rejected"
                self.save(receipt, state)
                return {"status": state["status"]}
            try:
                state = json.loads(receipt.read_text())
            except (OSError, ValueError):
                return {"status": "no_receipt"}
            if (not isinstance(state, dict) or state.get("user_id") != peer
                    or state.get("status") != "sent"
                    or type(state.get("message_id")) is not int):
                return {"status": "no_recallable_receipt"}
            result = await self.transport.call("delete_msg", {"message_id": state["message_id"]})
            if (isinstance(result, dict) and result.get("status") == "ok"
                    and outbound.send_group_msg_succeeded(result)):
                state["status"] = "recalled"
                self.save(receipt, state)
                return {"status": "recalled"}
            return {"status": "recall_unconfirmed"}


def router(probe: Probe, token_getter) -> APIRouter:
    routes = APIRouter()

    def authorize(request: Request) -> None:
        token = token_getter()
        if (not request.client or request.client.host not in {"127.0.0.1", "::1"}
                or not token or not app_helpers.request_is_authorized(request.headers, token)):
            raise HTTPException(status_code=401, detail="unauthorized")

    @routes.get("/voice/private-smoke")
    async def status(request: Request):
        authorize(request)
        return probe.status()

    @routes.post("/voice/private-smoke/{action}/{sample}")
    async def execute(action: str, sample: str, request: Request):
        authorize(request)
        try:
            return await probe.run(action, sample)
        except Exception:
            # The durable marker remains on disk if sending might have happened.
            return {"status": "operation_unconfirmed"}

    return routes
