from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import threading
import time

import pytest
from PIL import Image, ImageDraw, ImageFont

from qq_hermes_bridge import local_ocr


def test_config_clamps_invalid_and_nonfinite_values():
    config = local_ocr.LocalOCRConfig(
        det_max_side="invalid",
        use_angle_cls="yes",
        min_confidence=float("nan"),
        max_lines=-1,
        max_result_chars=999999,
    )

    assert config.det_max_side == 1024
    assert config.use_angle_cls is False
    assert config.min_confidence == 0.5
    assert config.max_lines == 1
    assert config.max_result_chars == 4000


def test_engine_is_lazy_exact_and_warmup_is_idempotent():
    calls = []

    class FakeEngine:
        def __call__(self, _content):
            return [], None

    def factory(**kwargs):
        calls.append(kwargs)
        return FakeEngine()

    engine = local_ocr.RapidOCRLocalEngine(
        local_ocr.LocalOCRConfig(
            det_max_side=960,
            use_angle_cls=True,
            min_confidence=0.65,
        ),
        engine_factory=factory,
    )

    assert engine.safe_status()["initialized"] is False
    first = engine.warmup()
    second = engine.warmup()

    assert first.status == second.status == "ok"
    assert len(calls) == 1
    assert calls[0] == {
        "text_score": 0.65,
        "use_angle_cls": True,
        "det_model_path": None,
        "det_limit_type": "max",
        "det_limit_side_len": 960,
    }
    assert engine.safe_status() == {
        "available": True,
        "initialized": True,
        "prewarmed": True,
        "last_status": "ok",
    }


def test_result_filters_confidence_normalizes_and_bounds_content():
    class FakeEngine:
        def __call__(self, _content):
            return [
                [[], "  第一行\n内容  ", "0.90"],
                [[], "低分", 0.49],
                [[], "第二行", 0.75],
                [[], "第三行被行数限制", 0.99],
            ], [0.1, 0.0, 0.1]

    engine = local_ocr.RapidOCRLocalEngine(
        local_ocr.LocalOCRConfig(
            min_confidence=0.5,
            max_lines=2,
            max_result_chars=12,
        ),
        engine_factory=lambda **_kwargs: FakeEngine(),
    )

    result = engine.recognize(b"prepared")

    assert result.status == "ok"
    assert result.text == "第一行 内容\n第二行"
    assert result.line_count == 2
    assert result.mean_confidence == pytest.approx(0.825)
    assert "prepared" not in repr(result)
    assert result.text not in repr(result)


@pytest.mark.parametrize(
    ("raw", "error"),
    (
        ("invalid", "invalid_result"),
        (({}, None), "invalid_result"),
        (([[[], "text", object()]], None), "invalid_result"),
        (([[[], "text", float("inf")]], None), "invalid_result"),
    ),
)
def test_malformed_results_map_to_fixed_content_safe_error(raw, error):
    class FakeEngine:
        def __call__(self, _content):
            return raw

    engine = local_ocr.RapidOCRLocalEngine(
        engine_factory=lambda **_kwargs: FakeEngine(),
    )
    result = engine.recognize(b"private-bytes")

    assert result.status == "error"
    assert result.error == error
    assert "private-bytes" not in repr(result)


def test_missing_dependency_init_and_inference_failures_are_fixed(monkeypatch):
    unavailable = local_ocr.RapidOCRLocalEngine()
    monkeypatch.setattr(unavailable, "dependency_available", lambda: False)
    assert unavailable.warmup().error == "dependency_unavailable"

    init_failure = local_ocr.RapidOCRLocalEngine(
        engine_factory=lambda **_kwargs: (_ for _ in ()).throw(RuntimeError("PRIVATE")),
    )
    assert init_failure.warmup().error == "engine_init_error"

    class FailingEngine:
        def __call__(self, _content):
            raise RuntimeError("PRIVATE")

    inference_failure = local_ocr.RapidOCRLocalEngine(
        engine_factory=lambda **_kwargs: FailingEngine(),
    )
    result = inference_failure.recognize(b"content")
    assert result.error == "inference_error"
    assert "PRIVATE" not in repr(result)


def test_single_engine_lock_serializes_calls():
    state_lock = threading.Lock()
    active = 0
    max_active = 0

    class SlowEngine:
        def __call__(self, _content):
            nonlocal active, max_active
            with state_lock:
                active += 1
                max_active = max(max_active, active)
            time.sleep(0.03)
            with state_lock:
                active -= 1
            return [[[0], "ok", 0.9]], None

    engine = local_ocr.RapidOCRLocalEngine(
        engine_factory=lambda **_kwargs: SlowEngine(),
    )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(engine.recognize, (b"one", b"two")))

    assert [result.status for result in results] == ["ok", "ok"]
    assert max_active == 1


def test_installed_engine_recovers_invented_tokens_with_bounded_latency():
    pytest.importorskip("rapidocr_onnxruntime")
    font_path = "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc"
    try:
        font = ImageFont.truetype(font_path, 36, index=0)
    except OSError:
        pytest.skip("synthetic CJK font unavailable")

    image = Image.new("RGB", (1000, 360), "white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 55), "本地识别测试 2026", font=font, fill="black")
    draw.text((40, 145), "RAPIDOCR LOCAL PATH", font=font, fill="black")
    output = BytesIO()
    image.save(output, format="PNG")

    engine = local_ocr.RapidOCRLocalEngine()
    assert engine.warmup().status == "ok"
    started = time.monotonic()
    result = engine.recognize(output.getvalue())
    duration = time.monotonic() - started

    assert result.status == "ok"
    assert "2026" in result.text
    assert "RAPIDOCR" in result.text.upper()
    assert duration < 2.0
