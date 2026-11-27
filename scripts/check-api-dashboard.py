"""Offline Chromium checks for the API dashboard; serves invented loopback fixtures only."""
import argparse
import asyncio
import base64
import json
import os
import shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import tempfile
import threading
import time
from urllib.parse import urlsplit, parse_qs
import urllib.request

import websockets

ROOT = Path(__file__).resolve().parents[1]
mode = {'state': 'available', 'fail': False, 'slow': False, 'state_fail': False}
calls = []


def api(group):
    now = time.time()
    good = mode['state'] == 'available'
    row = {'role': 'primary', 'label': '文字主模型', 'source': 'OpenCode Zen（本机代理）',
           'model': 'fixture-' + str(group), 'enabled': True, 'ready': True, 'status': mode['state'],
           'calls': 10, 'successes': 9, 'failures': 1, 'last_at': now - 5,
           'last_success_at': now - 5 if good else now - 50, 'last_failure_at': now - 50 if good else now - 5,
           'last_http_status': 200 if good else 429, 'last_reason': 'ok' if good else 'http_error',
           'success_rate': .9, 'average_duration_ms': 1400, 'p95_duration_ms': 3500,
           'consecutive_failures': 0 if good else 1}
    return {'ok': True, 'enabled': True, 'ledger_unavailable': False, 'generated_at': now,
            'selected_group_id': group, 'window_seconds': 900, 'fresh_seconds': 300,
            'routes': [row, {**row, 'role': 'vision', 'label': '图片识别', 'source': '<img src=x onerror="window.injected=1">',
                            'model': '<script>window.injected=1</script>', 'status': 'unknown', 'last_at': None},
                       {**row, 'role': 'fallback', 'label': '文字备用模型', 'native_fallback_supported': False}],
            'summary': {'calls': 10, 'successes': 9, 'failures': 1, 'success_rate': .9,
                        'average_duration_ms': 1400, 'latency_known_calls': 10}}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        parsed = urlsplit(self.path)
        params = parse_qs(parsed.query)
        calls.append(parsed.path)
        status = 200
        group = int(params.get('group_id', [10001])[0])
        if parsed.path == '/admin':
            body = (ROOT / 'qq_hermes_bridge/admin_dashboard.html').read_bytes()
            kind = 'text/html; charset=utf-8'
        else:
            kind = 'application/json'
            if parsed.path == '/admin/state':
                status = 503 if mode['state_fail'] else 200
                data = {'runtime': {'status': 'running', 'uptime_seconds': 600, 'counters': {}, 'pending': {}},
                        'connection': {'enabled': True, 'connected': True, 'online': True},
                        'selected_group_id': group, 'reply_errors': {'total': 0},
                        'model_routing': {'http': {'primary': {'ready': True}}, 'selected_group': {'model': 'fixture'}},
                        'reply_trace': {'enabled': True},
                        'groups': [{'group_id': g, 'allowed': True, 'queues': {}, 'context': {}} for g in [10001, 10002]]}
            elif parsed.path == '/admin/api-status':
                data = api(group)
                if mode['slow'] and group == 10001:
                    time.sleep(.6)
                status = 503 if mode['fail'] else 200
            elif parsed.path == '/admin/model-usage':
                data = {'enabled': False, 'window_hours': 24}
            elif parsed.path == '/admin/availability':
                data = {'enabled': False, 'window_hours': 24}
            else:
                data, status = {}, 404
            body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.end_headers()
        try:
            self.wfile.write(body)
        except BrokenPipeError:
            pass


class CDP:
    def __init__(self, ws):
        self.ws, self.seq, self.errors = ws, 0, []

    async def call(self, method, params=None):
        self.seq += 1
        ident = self.seq
        await self.ws.send(json.dumps({'id': ident, 'method': method, 'params': params or {}}))
        while True:
            reply = json.loads(await self.ws.recv())
            if reply.get('method') == 'Runtime.exceptionThrown':
                self.errors.append(reply['params'])
            if reply.get('id') == ident:
                assert 'error' not in reply, reply
                return reply.get('result', {})

    async def js(self, source):
        reply = await self.call('Runtime.evaluate', {'expression': source, 'awaitPromise': True, 'returnByValue': True})
        assert 'exceptionDetails' not in reply, reply
        return reply.get('result', {}).get('value')

    async def wait(self, expression):
        for _ in range(100):
            if await self.js(expression):
                return
            await asyncio.sleep(.05)
        raise AssertionError(expression)


async def verify():
    pages = json.load(urllib.request.urlopen(f'http://127.0.0.1:{debug_port}/json/list'))
    page = next(p for p in pages if p['type'] == 'page')
    async with websockets.connect(page['webSocketDebuggerUrl'], max_size=8 * 1024 * 1024) as ws:
        c = CDP(ws)
        await c.call('Runtime.enable')
        await c.call('Page.enable')
        await c.call('Emulation.setDeviceMetricsOverride', {'width': 1280, 'height': 1100, 'deviceScaleFactor': 1, 'mobile': False})
        await c.call('Page.navigate', {'url': f'http://127.0.0.1:{server.server_port}/admin'})
        await c.wait("document.getElementById('api-state')?.textContent==='可用'")
        assert await c.js("document.getElementById('api-source').textContent") == 'OpenCode Zen（本机代理）'
        assert await c.js("document.getElementById('api-model').textContent") == 'fixture-10001'
        assert await c.js("document.getElementById('api-rate').textContent") == '90.0%'
        assert await c.js("document.getElementById('api-latency').textContent") == '1.40 秒'
        assert await c.js("document.getElementById('api-rows').children.length") == 3
        assert await c.js("document.getElementById('api-rows').textContent.includes('仅普通文字备用')")
        assert not await c.js('Boolean(window.injected)')
        assert not await c.js("document.querySelector('#api-rows img, #api-rows script')!==null")
        await c.js("document.getElementById('auto-refresh').click()")
        image = await c.call('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': False})
        (artifacts / 'api-monitor-desktop.png').write_bytes(base64.b64decode(image['data']))
        mode['slow'] = True
        await c.js('loadApiStatus(); undefined')
        mode['state_fail'] = True
        await c.js('refreshAll()')
        assert await c.js("document.getElementById('api-state').textContent") == '刷新失败'
        assert await c.js("document.getElementById('api-note').textContent.includes('上次成功读取')")
        assert await c.js("document.getElementById('api-model').textContent") == 'fixture-10001'
        await asyncio.sleep(.7)
        assert await c.js("document.getElementById('api-state').textContent") == '刷新失败'
        mode['slow'] = False
        mode['state_fail'] = False
        await c.js('refreshAll()')
        assert await c.js("document.getElementById('api-state').textContent") == '可用'
        mode['state'] = 'unavailable'
        await c.js('refreshAll()')
        assert await c.js("document.getElementById('api-state').textContent") == '最近调用失败'
        assert await c.js("document.getElementById('api-rows').textContent.includes('HTTP 429 · 请求限流')")
        mode['state'] = 'stale'
        await c.js('refreshAll()')
        assert await c.js("document.getElementById('api-state').textContent") == '待验证（记录过期）'
        mode['fail'] = True
        await c.js('refreshAll()')
        assert await c.js("document.getElementById('api-state').textContent") == '刷新失败'
        assert await c.js("document.getElementById('api-note').textContent.includes('上次成功读取')")
        assert await c.js("document.getElementById('api-model').textContent") == 'fixture-10001'
        mode.update(fail=False, state='available', slow=True)
        await c.js('loadApiStatus(); undefined')
        await c.js('selectGroup(10002); undefined')
        await c.wait("document.getElementById('api-model').textContent==='fixture-10002'")
        await asyncio.sleep(.7)
        assert await c.js("document.getElementById('api-model').textContent") == 'fixture-10002'
        mode['slow'] = False
        await c.call('Emulation.setDeviceMetricsOverride', {'width': 390, 'height': 844, 'deviceScaleFactor': 1, 'mobile': True})
        assert await c.js('document.documentElement.scrollWidth<=390')
        assert await c.js("document.getElementById('api-rows').closest('.table-wrap').scrollWidth > document.getElementById('api-rows').closest('.table-wrap').clientWidth")
        await c.js("document.getElementById('api-heading').scrollIntoView()")
        image = await c.call('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': False})
        (artifacts / 'api-monitor-mobile.png').write_bytes(base64.b64decode(image['data']))
        assert not c.errors, c.errors
        assert not any(p in calls for p in ['/onebot', '/test', '/v1/chat/completions'])
        print('Browser passed: sources, availability, 429, stale, API/state refresh failures, fallback scope, request race, safe text, desktop/mobile; no chat/model requests.')


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--chromium', default=os.getenv('CHROMIUM') or shutil.which('chromium') or shutil.which('chromium-browser') or shutil.which('google-chrome'),
                    help='Path to a Chromium executable')
parser.add_argument('--output-dir', type=Path, help='Optional screenshot/log directory')
args = parser.parse_args()
if not args.chromium:
    parser.error('Provide --chromium or set CHROMIUM to the browser executable')

server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
try:
    with tempfile.TemporaryDirectory(prefix='esti-api-browser-') as work:
        work = Path(work)
        artifacts = args.output_dir or work
        artifacts.mkdir(parents=True, exist_ok=True)
        profile = work / 'profile'
        with (artifacts / 'browser.log').open('w') as log:
            browser = subprocess.Popen([args.chromium, '--headless', '--no-sandbox',
                '--disable-gpu', '--disable-dev-shm-usage', '--no-first-run', '--disable-background-networking',
                '--remote-debugging-address=127.0.0.1', '--remote-debugging-port=0',
                '--user-data-dir=' + str(profile), 'about:blank'], stdout=log, stderr=log)
            try:
                for _ in range(100):
                    if (profile / 'DevToolsActivePort').exists():
                        debug_port = int((profile / 'DevToolsActivePort').read_text().splitlines()[0])
                        break
                    if browser.poll() is not None:
                        raise RuntimeError('Headless browser failed to start; inspect browser.log')
                    time.sleep(.1)
                else:
                    raise RuntimeError('Browser startup timed out')
                asyncio.run(verify())
            finally:
                browser.terminate()
                try:
                    browser.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    browser.kill()
                    browser.wait(timeout=5)
finally:
    server.shutdown()
    server.server_close()
