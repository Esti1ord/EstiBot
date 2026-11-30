import asyncio
import json

import httpx
import pytest

from qq_hermes_bridge import group_file_reader
from test_direct_reply_inflight import load_bridge_module
from test_rich_card_and_structured_fetch import pdf_bytes
from test_telegram_adapter import GROUP, runtime, update


def test_pdf_extraction_stops_on_first_full_page(monkeypatch):
    import pypdf
    from types import SimpleNamespace
    cap = group_file_reader.MAX_EXTRACTED_CHARS
    pages = [SimpleNamespace(extract_text=lambda: '页' * cap),
             SimpleNamespace(extract_text=lambda: pytest.fail('extracted beyond cap'))]
    monkeypatch.setattr(pypdf, 'PdfReader', lambda *args, **kwargs: SimpleNamespace(pages=pages))
    assert group_file_reader._extract('note.pdf', b'%PDF-example') == '页' * cap


@pytest.mark.parametrize('quoted', [False, True])
@pytest.mark.parametrize('name,raw,expected', [('note.txt', b'Test note', 'Test note'),
                                              ('note.pdf', pdf_bytes(), 'Test PDF page')])
def test_telegram_document_reader(monkeypatch, quoted, name, raw, expected):
    def handle(request):
        if request.method == 'GET':
            return httpx.Response(200, content=raw)
        assert request.url.path.endswith('/getFile') and json.loads(request.content)['file_id'] == 'document123'
        return httpx.Response(200, json={'ok': True, 'result': {'file_path': 'doc/file', 'file_size': len(raw)}})
    value = runtime(handle)
    bridge = load_bridge_module()
    monkeypatch.setattr(bridge, 'TELEGRAM_RUNTIME', value)
    doc = {'file_id': 'document123', 'file_name': name, 'file_size': len(raw)}
    message = update(reply_to_message={'message_id': 7, 'document': doc}) if quoted else update(document=doc)
    _, event = value.normalize_update(message)
    records = group_file_reader.records_for_event(event, [], GROUP)
    assert records[0].relation == ('reply' if quoted else 'current')
    reader = group_file_reader.GroupFileReader(records, group_id=GROUP, resolve_file_url=bridge.resolve_group_file_url)

    async def run():
        assert expected in json.loads(await reader.execute({'file': 1}))['text']
        await value.close()
    asyncio.run(run())
