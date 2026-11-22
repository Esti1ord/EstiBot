"""Loopback-only, single-flight adapter for a separately installed GPT-SoVITS."""
from __future__ import annotations

import asyncio
from array import array
from contextlib import asynccontextmanager, redirect_stdout, redirect_stderr
import io
from itertools import groupby
import json
import math
import os
from pathlib import Path
import sys
import wave

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

from .voice_output import Audio, MAX_AUDIO_BYTES, MAX_AUDIO_SECONDS, parse_script, script_payload, validate_wav


def amplify_pcm(pcm: bytes, gain_db: float, sample_rate: int = 32000) -> bytes:
    """Gain plus an offline smoothed peak limiter; never a noise-removal claim."""
    if not 0 <= gain_db <= 24 or not 8000 <= sample_rate <= 96000:
        raise ValueError("voice:gain")
    if not pcm or gain_db == 0:
        return pcm
    samples = array("h")
    samples.frombytes(pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    peak = max(abs(sample) for sample in samples)
    if not peak:
        return pcm
    ceiling = int(32767 * 10 ** (-1 / 20))
    gain = 10 ** (gain_db / 20)
    if peak * gain <= ceiling:
        output = array("h", (round(sample * gain) for sample in samples))
    else:
        # The complete utterance is available: smooth recovery forwards, then
        # smooth attack backwards so attenuation starts before each transient.
        # Each pass only lowers gain, preserving the per-sample peak constraint.
        release = math.exp(-1 / (sample_rate * 0.08))
        attack = math.exp(-1 / (sample_rate * 0.005))
        envelope = array("d")
        level = 1.0
        for sample in samples:
            magnitude = abs(sample) * gain
            bound = min(1.0, ceiling / magnitude) if magnitude else 1.0
            level = min(bound, 1 - (1 - level) * release)
            envelope.append(level)
        level = 1.0
        for index in range(len(envelope) - 1, -1, -1):
            level = min(envelope[index], 1 - (1 - level) * attack)
            envelope[index] = level
        output = array("h", (round(sample * gain * level) for sample, level in zip(samples, envelope)))
    if sys.byteorder != "little":
        output.byteswap()
    return output.tobytes()


class SingleFlight:
    def __init__(self, synthesize):
        self.synthesize = synthesize
        self.pending = None

    def _run(self, text):
        try:
            return validate_wav(self.synthesize(text))
        except ValueError as error:
            return Audio({"voice:size": "size", "voice:duration": "duration"}.get(str(error), "failed"))
        except Exception:
            return Audio("failed")

    async def run(self, text):
        if self.pending is not None and not self.pending.done():
            return Audio("busy")
        task = asyncio.create_task(asyncio.to_thread(self._run, text))
        self.pending = task
        def completed(done):
            if self.pending is done:
                self.pending = None
        task.add_done_callback(completed)
        # Disconnect/cancellation cannot release the GPU slot prematurely.
        return await asyncio.shield(task)


def language_parameters(config: dict, language: str) -> tuple[dict, float, float]:
    """Chinese uses upstream defaults; Japanese keeps the existing listening setup."""
    if language not in {"zh", "ja"}:
        raise ValueError("voice:language")
    defaults = (1.0, 0.0, 0.0) if language == "zh" else (
        config.get("speed_factor", 0.85), config.get("leading_silence_seconds", 0.3),
        config.get("output_gain_db", 16.0))
    profile = config.get("language_profiles", {}).get(language, {})
    speed, lead, gain = (float(profile.get(key, default)) for key, default in zip(
        ("speed_factor", "leading_silence_seconds", "output_gain_db"), defaults))
    if not 0.5 <= speed <= 2.0 or not 0 <= lead <= 2.0:
        raise ValueError("voice:pacing")
    if not 0 <= gain <= 24:
        raise ValueError("voice:gain")
    # Omitted Chinese controls are resolved by the installed engine itself.
    inference = {"speed_factor": speed}
    if language == "ja":
        inference.update(text_split_method="cut5", batch_size=1, parallel_infer=False,
                         return_fragment=True, streaming_mode=False, seed=42)
    return inference, lead, gain


def load_engine(config_path):
    config = json.loads(Path(config_path).read_text())
    engine = Path(config["engine_root"]).resolve(strict=True)
    for key in ("gpt_weights", "sovits_weights", "bert_path", "hubert_path", "reference_audio"):
        config[key] = str(Path(config[key]).resolve(strict=True))
    if config["version"] not in {"v1", "v2", "v2Pro", "v2ProPlus"}:
        raise ValueError("voice:model_version")
    if not config.get("reference_text") or config.get("reference_language") not in {"ja", "zh"}:
        raise ValueError("voice:reference")
    profiles = {language: language_parameters(config, language) for language in ("zh", "ja")}
    os.chdir(engine)
    sys.path[:0] = [str(engine), str(engine / "GPT_SoVITS")]
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError("voice:cuda_unavailable")
    from GPT_SoVITS.TTS_infer_pack.TTS import TTS, TTS_Config
    model = TTS(TTS_Config({"custom": {
        "version": config["version"], "device": "cuda", "is_half": True,
        "t2s_weights_path": config["gpt_weights"], "vits_weights_path": config["sovits_weights"],
        "bert_base_path": config["bert_path"], "cnhuhbert_base_path": config["hubert_path"],
    }}))

    def synthesize(script):
        if not parse_script(script_payload(script)):
            raise ValueError("voice:script")
        chunks, sample_rate, size = [], None, 0
        # Upstream prints input text and may print exceptions. Never send these
        # to the service journal. The bridge observes fixed status enums only.
        with open(os.devnull, "w", encoding="utf-8") as sink, redirect_stdout(sink), redirect_stderr(sink):
            for language, spans in groupby(script, key=lambda span: span[0]):
                inference, leading_silence, gain_db = profiles[language]
                language_chunks = []
                for _, text in spans:
                    for rate, samples in model.run({
                        "text": text, "text_lang": "all_" + language, "ref_audio_path": config["reference_audio"],
                        "prompt_text": config["reference_text"], "prompt_lang": config["reference_language"],
                        **inference,
                    }):
                        if sample_rate is not None and sample_rate != rate:
                            raise ValueError("voice:rate")
                        if sample_rate is None:
                            # One lead-in for the whole utterance, not per language span.
                            silence = b"\0\0" * round(rate * leading_silence)
                            language_chunks.append(silence)
                            size += len(silence)
                        sample_rate = rate
                        chunk = samples.astype("<i2").tobytes()
                        size += len(chunk)
                        if size > MAX_AUDIO_BYTES - 44:
                            raise ValueError("voice:size")
                        if size > rate * 2 * MAX_AUDIO_SECONDS:
                            raise ValueError("voice:duration")
                        language_chunks.append(chunk)
                if not language_chunks or sample_rate is None:
                    raise ValueError("voice:empty")
                chunks.append(amplify_pcm(b"".join(language_chunks), gain_db, sample_rate))
        if not sample_rate or not chunks:
            raise ValueError("voice:empty")
        result = io.BytesIO()
        with wave.open(result, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(b"".join(chunks))
        return result.getvalue()

    return synthesize


def create_app(synthesize=None):
    @asynccontextmanager
    async def lifespan(app):
        if synthesize is None:
            with open(os.devnull, "w", encoding="utf-8") as sink, redirect_stdout(sink), redirect_stderr(sink):
                function = load_engine(os.environ["VOICE_ENGINE_CONFIG"])
            app.state.worker = SingleFlight(function)
            warmup = await app.state.worker.run((("zh", "你好。今天也请多关照。"),))
            if warmup.status != "ok":
                raise RuntimeError("voice:warmup_failed")
        yield

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    if synthesize is not None:
        app.state.worker = SingleFlight(synthesize)

    @app.get("/health")
    async def health():
        worker = getattr(app.state, "worker", None)
        return {"ready": worker is not None, "busy": bool(worker and worker.pending and not worker.pending.done())}

    @app.post("/tts")
    async def tts(request: Request):
        # Bound before JSON parsing; no arbitrary audio paths or model controls.
        payload = bytearray()
        async for chunk in request.stream():
            if len(payload) + len(chunk) > 32768:
                return JSONResponse({"status": "size"}, status_code=413)
            payload.extend(chunk)
        try:
            data = json.loads(payload)
            if type(data) is not dict or set(data) != {"segments"}:
                raise ValueError()
            script = parse_script(data["segments"])
            if not script:
                raise ValueError()
        except (ValueError, UnicodeError):
            return JSONResponse({"status": "input"}, status_code=400)
        result = await app.state.worker.run(script)
        if result.status != "ok":
            return JSONResponse({"status": result.status}, status_code=503 if result.status == "busy" else 502)
        return Response(result.data, media_type="audio/wav")

    return app
