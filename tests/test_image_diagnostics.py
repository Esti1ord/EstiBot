"""Image failures persist safe structure/categories, never provider content."""
import asyncio
import json

import httpx
import pytest

from qq_hermes_bridge import image_diagnostics as diag, image_generation as ig, model_usage


@pytest.mark.parametrize("status,payload,category,shape,reason", [
    (400, {"error": {"code": "content_policy_violation", "message": "private"}}, "policy_rejection", "missing", "http_error"),
    (400, {"error": {"message": "Rejected by safety system"}}, "policy_rejection", "missing", "http_error"),
    (400, {"error": {"message": "private unknown explanation"}}, "invalid_request", "missing", "http_error"),
    (401, {"error": "private"}, "authentication", "missing", "http_error"),
    (429, {"error": {"code": "insufficient_quota"}}, "quota", "missing", "http_error"),
    (429, {}, "rate_limit", "missing", "http_error"),
    (404, {"error": {"code": "model_not_found"}}, "model_unavailable", "missing", "http_error"),
    (503, {}, "upstream", "missing", "http_error"),
    (200, {"data": []}, "none", "empty", "invalid_image"),
    (200, {"data": {}}, "none", "not_array", "invalid_image"),
    (200, {"data": [{}, {}]}, "none", "multiple", "invalid_image"),
    (200, {"error": {"code": "content_policy_violation"}}, "policy_rejection", "missing", "invalid_image"),
    (200, {"data": [{"url": "https://private.invalid/image"}]}, "none", "single", "invalid_image"),
])
def test_http_and_image_shape_diagnostics(monkeypatch, status, payload, category, shape, reason):
    monkeypatch.setenv("IMAGE_KEY", "private-key")
    records = []
    original = model_usage.record
    monkeypatch.setattr(model_usage, "record", lambda *a, **kw: records.append(original(*a, **kw)))
    client = ig.Client(ig.Route("https://private.invalid/v1", "IMAGE_KEY", "synthetic"), ig.Route("", "", ""),
        transport=httpx.MockTransport(lambda req: httpx.Response(status, json=payload)))
    with pytest.raises(ig.GenerationError) as caught:
        asyncio.run(client.generate("private prompt"))
    assert str(caught.value) == ("content_blocked" if category == "policy_rejection" else reason)
    assert caught.value.diagnostics["provider_error"] == category
    assert caught.value.diagnostics["image_data_shape"] == shape
    assert len(records) == 1 and records[0]["http_status"] == status
    assert records[0]["provider_error"] == category and records[0]["image_data_shape"] == shape
    assert records[0]["response_format"] == "json"
    assert records[0]["response_state"] == "invalid"
    if status == 200 and shape != "single":
        assert records[0]["image_error_stage"] == "response_shape"
    assert "private" not in json.dumps(records) + json.dumps(caught.value.diagnostics) + str(caught.value)


@pytest.mark.parametrize("body,expected", [(b"private HTML", "non_json"), (b"", "empty"),
                                           (b"private" * 11000, "truncated")])
def test_error_body_is_bounded_and_never_retained(monkeypatch, body, expected):
    monkeypatch.setenv("IMAGE_KEY", "private-key")
    client = ig.Client(ig.Route("https://invalid.test/v1", "IMAGE_KEY", "synthetic"), ig.Route("", "", ""),
        transport=httpx.MockTransport(lambda req: httpx.Response(502, content=body)))
    with pytest.raises(ig.GenerationError) as caught:
        asyncio.run(client.generate("invented"))
    assert str(caught.value) == "http_error"
    assert caught.value.diagnostics["response_format"] == expected
    assert caught.value.diagnostics["provider_error"] == "upstream"


def test_error_body_disconnect_keeps_known_http_failure(monkeypatch):
    monkeypatch.setenv("IMAGE_KEY", "synthetic")
    class Broken(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield b'{"error":'
            raise httpx.ReadError("private")
    client = ig.Client(ig.Route("https://invalid.test/v1", "IMAGE_KEY", "synthetic"), ig.Route("", "", ""),
        transport=httpx.MockTransport(lambda req: httpx.Response(400, stream=Broken())))
    with pytest.raises(ig.GenerationError) as caught:
        asyncio.run(client.generate("invented"))
    assert str(caught.value) == "http_error"
    assert caught.value.diagnostics["response_format"] == "unreadable"


def test_structure_is_independent_of_prompt_and_diagnostics_cannot_override_usage():
    assert diag.describe({"prompt": "content policy insufficient quota", "data": []}, 200)["provider_error"] == "none"
    record = model_usage.record(None, base_url="https://invalid.test", model="synthetic",
        http_status=400, diagnostics={"provider_error": "invalid_request", "http_status": 200,
                                      "image_field": "private", "prompt": "private"})
    assert record["http_status"] == 400 and record["provider_error"] == "invalid_request"
    assert "image_field" not in record and "private" not in json.dumps(record)


def test_image_field_types_and_safe_label_filter():
    for item, label in [(None, "invalid_item"), ({}, "missing"), ({"b64_json": 1}, "invalid_type"),
                        ({"b64_json": "private"}, "base64")]:
        assert diag.describe({"data": [item]}, 200)["image_field"] == label
    assert diag.safe_fields({key: "private" for key in diag.LABELS}) == {}
