"""One operator-authorized, fixed greeting sample over the bridge send owner."""
import asyncio
import json
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request

from . import app_helpers, chat_archive, outbound, voice_output
from .voice_private_smoke import Probe


SCRIPT = (("ja", "皆さん、こんばんは。ロキシーです。こうして声でお話しできるようになって、少し嬉しいです。これからも、よろしくお願いしますね。"),)


class Greeting:
    def __init__(self, root: Path, *, permitted, send):
        self.root, self.permitted, self.send = root, permitted, send
        self.lock = asyncio.Lock()

    async def run(self):
        async with self.lock:
            try:
                config = json.loads((self.root / "group-greeting.json").read_text())
                group = config['group_id']
                if set(config) != {'group_id'} or type(group) is not int or not self.permitted(group):
                    return {'status': 'disabled'}
                with (self.root / 'smoke/greeting.wav').open('rb') as source:
                    audio = voice_output.validate_wav(source.read(voice_output.MAX_AUDIO_BYTES + 1))
            except (OSError, ValueError, KeyError, TypeError):
                return {'status': 'unprepared'}
            if audio.status != 'ok':
                return {'status': 'invalid_audio'}
            receipt = self.root / 'group-greeting-receipt.json'
            state = {'status': 'uncertain', 'group_id': group}
            try:
                Probe.save(receipt, state, exclusive=True)
            except FileExistsError:
                return {'status': 'already_attempted'}
            try:
                result = await self.send(group, audio.segments(), voice_output.script_text(SCRIPT))
                mid = chat_archive.outbound_message_id(result)
                if outbound.send_group_msg_succeeded(result) and mid:
                    state.update(status='sent', message_id=mid)
                elif outbound.definitely_rejected(result):
                    state['status'] = 'rejected'
            except Exception:
                pass  # Retain uncertainty; never retry a possible send.
            Probe.save(receipt, state)
            return {'status': state['status']}


def router(probe: Greeting, token_getter):
    routes = APIRouter()

    @routes.post('/voice/group-greeting')
    async def send(request: Request):
        token = token_getter()
        if (not request.client or request.client.host not in {'127.0.0.1', '::1'} or not token
                or not app_helpers.request_is_authorized(request.headers, token)):
            raise HTTPException(status_code=401, detail='unauthorized')
        return await probe.run()

    return routes
