import asyncio
import json

import httpx
import pytest
from fastapi import FastAPI

from qq_hermes_bridge import voice_group_greeting
from test_voice_output import wav


@pytest.mark.parametrize('result,status', [
    ({'status':'ok','data':{'message_id':7}},'sent'),
    ({'status':'failed','retcode':100},'rejected'),
    ({'error':'timeout'},'uncertain'),
    ({'status':'ok','data':{}},'uncertain'),
])
def test_fixed_group_sample_durable_before_send_and_no_retry(tmp_path,result,status):
    (tmp_path/'group-greeting.json').write_text(json.dumps({'group_id':101}))
    (tmp_path/'smoke').mkdir()
    (tmp_path/'smoke/greeting.wav').write_bytes(wav())
    calls=[]
    async def send(group,message,transcript):
        assert json.loads((tmp_path/'group-greeting-receipt.json').read_text())['status']=='uncertain'
        calls.append(group)
        assert message[0]['type']=='record' and '皆さん' in transcript
        return result
    probe=voice_group_greeting.Greeting(tmp_path,permitted=lambda g:g==101,send=send)
    async def run():
        assert await probe.run()=={'status':status}
        assert await probe.run()=={'status':'already_attempted'}
        assert calls==[101]
    asyncio.run(run())


def test_loopback_auth_and_disabled_group(tmp_path):
    (tmp_path/'group-greeting.json').write_text(json.dumps({'group_id':101}))
    async def send(*args):
        pytest.fail('must not send')
    app=FastAPI()
    app.include_router(voice_group_greeting.router(voice_group_greeting.Greeting(
        tmp_path,permitted=lambda _:False,send=send),lambda:'test-token'))
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://local') as client:
            assert (await client.post('/voice/group-greeting')).status_code==401
            response=await client.post('/voice/group-greeting',headers={'Authorization':'Bearer test-token'})
            assert response.json()=={'status':'disabled'}
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app,client=('192.0.2.1',123)),base_url='http://local') as client:
            assert (await client.post('/voice/group-greeting',headers={'Authorization':'Bearer test-token'})).status_code==401
    asyncio.run(run())
