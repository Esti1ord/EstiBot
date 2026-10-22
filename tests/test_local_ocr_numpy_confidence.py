import pytest
from qq_hermes_bridge import local_ocr


@pytest.mark.parametrize('kind', ['float16', 'float32', 'float64', 'longdouble'])
def test_native_numpy_confidence_reaches_ocr_result(kind):
    import numpy as np
    class Engine:
        def __call__(self, _content):
            return [[[], 'invented text', getattr(np, kind)(0.75)]], None
    result = local_ocr.RapidOCRLocalEngine(engine_factory=lambda **_: Engine()).recognize(b'invented')
    assert result.status == 'ok' and result.text == 'invented text'
    assert result.mean_confidence == pytest.approx(.75)


@pytest.mark.parametrize('value', [float('nan'), float('inf'), -1, 2])
def test_numpy_invalid_confidence_remains_rejected(value):
    import numpy as np
    assert local_ocr._safe_confidence(np.float32(value)) is None


def test_arbitrary_float_conversion_is_not_invoked():
    class Hostile:
        def __float__(self):
            pytest.fail('arbitrary conversion')
    assert local_ocr._safe_confidence(Hostile()) is None
