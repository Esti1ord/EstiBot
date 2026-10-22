# Phase 5B.2: vendor confidence normalization

A synthetic replacement native engine returning actual NumPy floating scalars
reproduces invalid_result. Normalize only exact loaded NumPy float16/32/64/
longdouble values at the engine result boundary, then use the unchanged strict
public confidence parser. Do not make arbitrary __float__ objects acceptable.
This preserves the earlier probe's public parser rejection contract and all
frozen research thresholds, engine settings and observation behavior.

Synthetic engine cases, invalid/nonfinite values and hostile conversion are
covered in the 158-test passing set, including original probe compatibility.
Current pinned vendor output is not claimed broken; this is compatibility for
a reachable configured engine boundary. No new OCR/provider call or model.
Diff: local_ocr.py and test_local_ocr_numpy_confidence.py; shared rollback patch.
