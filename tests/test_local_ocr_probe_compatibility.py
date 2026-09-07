"""Invented-only checks at the vendor-internal diagnostic boundary."""
import numpy as np
import pytest

from qq_hermes_bridge import local_ocr


class Vendor:
    def __init__(self, score):
        self.score = score
        self.calls = 0
        self.returned = None
        self.forwarded = None
        self.boxes = [[0]]
        self.candidates = [("invented", score)]

    def filter_boxes_rec_by_score(self, dt_boxes, rec_res):
        self.calls += 1
        assert dt_boxes is self.boxes
        assert rec_res is self.candidates
        self.returned = (dt_boxes, rec_res) if self.score >= 0.5 else ([], [])
        return self.returned

    def __call__(self, _content):
        self.forwarded = self.filter_boxes_rec_by_score(self.boxes, self.candidates)
        boxes, rec_res = self.forwarded
        if not boxes:
            return None, None
        return [[box, rec[0], str(rec[1])] for box, rec in zip(boxes, rec_res)], None


def make_engine(vendor, *, enabled=True):
    return local_ocr.RapidOCRLocalEngine(
        local_ocr.LocalOCRConfig(empty_stage_shadow_enabled=enabled),
        engine_factory=lambda **_kwargs: vendor,
    )


@pytest.mark.parametrize("scalar", (float, np.float32, np.float64))
@pytest.mark.parametrize("score", (0.25, 0.5, 0.75))
def test_native_scores_preserve_result_and_filter_identity(scalar, score):
    vendor = Vendor(scalar(score))
    control_engine = make_engine(Vendor(scalar(score)), enabled=False)
    treatment_engine = make_engine(vendor)
    control = control_engine.recognize(b"invented")
    treatment = treatment_engine.recognize(b"invented")
    assert treatment_engine.config.cache_identity() == control_engine.config.cache_identity()
    fields = (
        "status", "text", "error", "line_count", "mean_confidence",
        "initialized", "prewarmed",
    )
    for field in fields:
        assert getattr(treatment, field) == getattr(control, field)
    assert vendor.calls == 1
    assert vendor.forwarded is vendor.returned
    assert type(vendor.candidates[0][1]) is scalar
    if score < 0.5:
        assert treatment.empty_stage == "below_confidence"
        assert treatment.diagnostic_available is True
    else:
        assert treatment.empty_stage == local_ocr.EMPTY_STAGE_NOT_APPLICABLE
        assert treatment.diagnostic_available is False


def test_installed_decoder_native_score_without_image_inference():
    pytest.importorskip("rapidocr_onnxruntime")
    installed = local_ocr.RapidOCRLocalEngine()
    assert installed.warmup().status == "ok"
    # Reuse the installed class but only decode invented probability arrays.
    decoder_type = type(installed._engine.text_recognizer.postprocess_op)
    decoder = object.__new__(decoder_type)
    decoder.character = ["blank", "invented"]
    candidates = decoder.decode(np.array([[1]]), np.array([[0.25]], dtype=np.float32))
    score = candidates[0][1]
    assert type(score) in (np.float32, np.float64)
    result = make_engine(Vendor(score)).recognize(b"invented")
    assert result.status == "empty"
    assert result.empty_stage == "below_confidence"
    assert result.diagnostic_available is True


@pytest.mark.parametrize("score", (0.25, 0.75))
def test_capture_failure_never_skips_filter_or_changes_inference(monkeypatch, score):
    vendor = Vendor(score)
    engine = make_engine(vendor)

    def fail(_value):
        raise RuntimeError("invented diagnostic failure")

    monkeypatch.setattr(engine, "_capture_empty_probe", fail)
    result = engine.recognize(b"invented")
    assert vendor.calls == 1
    assert vendor.forwarded is vendor.returned
    assert result.status == ("empty" if score < 0.5 else "ok")
    assert result.diagnostic_available is False
    if score < 0.5:
        assert result.empty_stage == "diagnostic_unavailable"
    assert "invented diagnostic failure" not in repr(result)


def test_vendor_failure_remains_inference_error():
    class FailingVendor(Vendor):
        def filter_boxes_rec_by_score(self, _boxes, _rec_res):
            self.calls += 1
            raise RuntimeError("invented vendor failure")

    vendor = FailingVendor(np.float64(0.25))
    result = make_engine(vendor).recognize(b"invented")
    assert result.error == "inference_error"
    assert vendor.calls == 1
    assert "invented vendor failure" not in repr(result)


@pytest.mark.parametrize("score", (
    np.float64("nan"), np.float32("inf"), np.float64(-0.1),
    np.float64(1.1), np.array([0.25]), np.bool_(True),
))
def test_hostile_scores_remain_unavailable(score):
    class EmptyVendor(Vendor):
        def filter_boxes_rec_by_score(self, _boxes, _rec_res):
            self.calls += 1
            self.returned = ([], [])
            return self.returned

    vendor = EmptyVendor(score)
    result = make_engine(vendor).recognize(b"invented")
    assert result.status == "empty"
    assert result.empty_stage == "diagnostic_unavailable"
    assert result.diagnostic_available is False
    assert vendor.calls == 1


def test_numeric_subclass_conversion_hook_is_not_called():
    class HostileScore(np.float64):
        def __float__(self):
            raise AssertionError("conversion must not execute")

    engine = make_engine(Vendor(0.25))
    assert engine.warmup().status == "ok"
    engine._reset_empty_probe()
    engine._capture_empty_probe([("invented", HostileScore(0.25))])
    assert engine._empty_probe_valid is False


@pytest.mark.parametrize("enabled", (False, True))
def test_optional_numpy_failure_preserves_builtin_results(monkeypatch, enabled):
    def fail(_name):
        if not enabled:
            pytest.fail("disabled probe must not import numpy")
        raise ImportError("invented unavailable dependency")

    monkeypatch.setattr(local_ocr.importlib, "import_module", fail)
    result = make_engine(Vendor(0.25), enabled=enabled).recognize(b"invented")
    assert result.status == "empty"
    assert result.diagnostic_available is enabled


def test_public_result_parser_still_rejects_internal_native_scores():
    assert local_ocr._safe_confidence(np.float64(0.25)) is None
    assert local_ocr._safe_confidence(np.float32(0.25)) is None
