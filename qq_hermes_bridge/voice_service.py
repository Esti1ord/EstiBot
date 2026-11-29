"""Loopback-only, single-flight adapter for a separately installed GPT-SoVITS."""
from __future__ import annotations

import asyncio
from array import array
from collections.abc import Callable
from contextlib import asynccontextmanager, contextmanager, redirect_stdout, redirect_stderr
import io
from itertools import groupby
import json
import logging
import math
import os
from pathlib import Path
import sys
import tempfile
import wave

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

from .voice_output import Audio, MAX_AUDIO_BYTES, MAX_AUDIO_SECONDS, parse_script, public_song, script_payload, validate_wav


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


def master_pcm(pcm: bytes, target_rms_db: float, sample_rate: int = 32000, *, vocal_reverb: bool = False) -> bytes:
    if not pcm:
        return pcm
    import numpy as np

    samples = np.frombuffer(pcm, dtype='<i2').astype(np.float64) / 32768
    frequencies = np.fft.rfftfreq(samples.size, 1 / sample_rate)
    samples = np.fft.irfft(np.fft.rfft(samples) * np.clip((frequencies - 50) / 15, 0, 1), n=samples.size)
    if vocal_reverb:
        times = np.arange(round(0.42 * sample_rate)) / sample_rate
        impulse = np.random.default_rng(42).normal(size=times.size) * np.exp(-times / 0.11)
        spectrum = np.fft.rfft(impulse)
        spectrum[np.fft.rfftfreq(times.size, 1 / sample_rate) > 5500] = 0
        impulse = np.fft.irfft(spectrum, n=times.size)
        impulse[times < 0.018] = 0
        impulse /= np.linalg.norm(impulse)
        size = 1 << (samples.size + times.size - 2).bit_length()
        wet = np.fft.irfft(np.fft.rfft(samples, size) * np.fft.rfft(impulse, size), n=size)
        samples = 0.88 * samples + 0.12 * wet[:samples.size]
    frame = max(1, round(sample_rate * 0.05))
    starts = np.arange(0, samples.size, frame)
    levels = np.sqrt(np.add.reduceat(samples ** 2, starts) / np.minimum(frame, samples.size - starts))
    active = levels[levels > 0.12 * levels.max()]
    if active.size:
        samples *= min(12.0, 10 ** (target_rms_db / 20) / max(np.median(active), 1e-6))
    if np.max(np.abs(samples)) > 0.891:
        samples = 0.891 * np.tanh(samples / 0.891)
    return (samples * 32768).astype('<i2').tobytes()


class SingleFlight:
    def __init__(self, synthesize):
        self.synthesize = synthesize
        self.pending = None

    def _run(self, fn, arg):
        try:
            return validate_wav(fn(arg))
        except ValueError as error:
            return Audio({"voice:size": "size", "voice:duration": "duration", "voice:not_found": "not_found",
                          "voice:song": "not_found"}.get(str(error), "failed"))
        except Exception:
            return Audio("failed")

    async def run(self, text):
        return await self.run_call(self.synthesize, text)

    async def run_call(self, fn, arg):
        if self.pending is not None and not self.pending.done():
            return Audio("busy")
        task = asyncio.create_task(asyncio.to_thread(self._run, fn, arg))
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
    profiles = config.get('language_profiles', {})
    if not isinstance(profiles, dict):
        raise ValueError('voice:profile')
    profile = profiles.get(language, {})
    if not isinstance(profile, dict):
        raise ValueError('voice:profile')
    for key in ('speed_factor', 'leading_silence_seconds', 'output_gain_db'):
        if key in profile and (type(profile[key]) not in (int, float) or not math.isfinite(profile[key])):
            raise ValueError('voice:profile')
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
    enums = {'text_lang': ('zh', 'all_zh', 'ja', 'all_ja'), 'text_split_method': tuple(f'cut{index}' for index in range(6))}
    ranges = {'batch_size': (int, 1, 16), 'top_k': (int, 1, 100), 'temperature': (float, 0.05, 2),
              'top_p': (float, 0.05, 1), 'repetition_penalty': (float, 0.8, 2), 'fragment_interval': (float, 0, 1)}
    for key, value in profile.items():
        if key in enums:
            valid = value in enums[key]
        elif key in ranges:
            kind, low, high = ranges[key]
            valid = (type(value) is int or kind is float and type(value) is float) and low <= value <= high
        elif key in ('parallel_infer', 'split_bucket', 'return_fragment', 'streaming_mode'):
            valid = type(value) is bool
        elif key == 'seed':
            valid = type(value) is int
        else:
            continue
        if not valid:
            raise ValueError('voice:profile')
        inference[key] = value
    return inference, lead, gain


def load_engine(config_path):
    config = json.loads(Path(config_path).read_text(encoding='utf-8'))
    engine = Path(config["engine_root"]).resolve(strict=True)
    for key in ("gpt_weights", "sovits_weights", "bert_path", "hubert_path", "reference_audio"):
        config[key] = str(Path(config[key]).resolve(strict=True))
    if config["version"] not in {"v1", "v2", "v2Pro", "v2ProPlus"}:
        raise ValueError("voice:model_version")
    if not config.get("reference_text") or config.get("reference_language") not in {"ja", "zh"}:
        raise ValueError("voice:reference")
    profiles = {language: language_parameters(config, language) for language in ("zh", "ja")}
    target = config.get('target_rms_db')
    if target is not None and not -36 <= float(target) <= -6:
        raise ValueError('voice:target_rms_db')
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
                    call_inference = inference.copy()
                    if language == 'zh' and call_inference.get('text_split_method') == 'cut0' and len(text) > 120:
                        call_inference.update(text_split_method='cut3', fragment_interval=0.14)
                    for rate, samples in model.run({
                        "text": text, "text_lang": call_inference.pop('text_lang', 'all_' + language), "ref_audio_path": config["reference_audio"],
                        "prompt_text": config["reference_text"], "prompt_lang": config["reference_language"],
                        **call_inference,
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
            pcm = b''.join(chunks)
            wav.writeframes(master_pcm(pcm, float(target), sample_rate) if target is not None else pcm)
        return result.getvalue()

    return synthesize


def load_singing(config: dict) -> tuple[list[dict], Callable[[str], bytes] | None]:
    settings = config.get('singing')
    if not settings:
        return [], None
    root = Path(settings['rvc_root']).resolve(strict=True)
    directory = Path(settings['songs_dir']).resolve() if settings.get('songs_dir') else None
    index = Path(settings['index_path']).resolve(strict=True)
    model_name = settings['model_name']
    index_rate, protect = float(settings.get('index_rate', 0.12)), float(settings.get('protect', 0.35))
    rms_mix_rate = float(settings.get('rms_mix_rate', 1.0))
    target = float(settings.get('sing_rms_db', settings.get('target_rms_db', -18.0)))
    if not (0 <= index_rate <= 1 and 0 <= protect <= 1 and 0 <= rms_mix_rate <= 1 and -36 <= target <= -6):
        raise ValueError('voice:singing')

    def asset(name):
        if not isinstance(name, str) or not name:
            raise ValueError('voice:catalog')
        path = (directory / name).resolve(strict=True)
        if not path.is_relative_to(directory) or not path.is_file():
            raise ValueError('voice:catalog')
        return path

    catalog, tracks = [], {}
    catalog_path = directory / 'catalog.json' if directory else None
    entries = json.loads(catalog_path.read_bytes()) if catalog_path and catalog_path.exists() else []
    if not isinstance(entries, list):
        raise ValueError('voice:catalog')
    for item in entries:
        meta = public_song(item)
        if not meta or meta['song_id'] in tracks:
            raise ValueError('voice:catalog')
        pitch = item.get('pitch_shift')
        if pitch is not None and type(pitch) is not int:
            raise ValueError('voice:catalog')
        tracks[meta['song_id']] = (asset(item.get('vocal_file')), asset(item['inst_file']) if item.get('inst_file') is not None else None, pitch or 0)
        catalog.append(meta)

    os.environ.setdefault('TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD', '1')
    os.environ.setdefault('RVC_CUDA_GRAPH', '0')
    os.environ.update(weight_root=str(root / 'assets/weights'), index_root=str(index.parent),
                      outside_index_root=str(index.parent), rmvpe_root=str(root / 'assets/rmvpe'))
    rvc_modules = {}

    def detach_modules():
        return {name: sys.modules.pop(name) for name in list(sys.modules)
                if name.partition('.')[0] in {'configs', 'tools', 'i18n', 'infer'}}

    @contextmanager
    def rvc_context():
        cwd, paths, argv = Path.cwd(), sys.path[:], sys.argv
        previous = detach_modules()
        try:
            os.chdir(root)
            sys.path[:0] = [str(root), str(root / 'tools')]
            sys.argv = argv[:1]
            sys.modules.update(rvc_modules)
            with open(os.devnull, 'w', encoding='utf-8') as sink, redirect_stdout(sink), redirect_stderr(sink):
                yield
        finally:
            rvc_modules.update(detach_modules())
            sys.modules.update(previous)
            sys.path[:] = paths
            sys.argv = argv
            os.chdir(cwd)

    from . import song_cover
    separator = None
    live = settings.get('separator_model') and settings.get('separator_config')
    if live:
        model_path = Path(settings['separator_model']).resolve(strict=True)
        config_path = Path(settings['separator_config']).resolve(strict=True)
        cache = song_cover.SongCache(settings.get('cache_dir', root.parent / 'song-cache'), settings.get('cache_limit', 40))
        clip_seconds = float(settings.get('clip_seconds', 35))
        if not 1 <= clip_seconds <= MAX_AUDIO_SECONDS - 2:
            raise ValueError('voice:clip_seconds')
    with rvc_context():
        from configs.config import Config
        from infer.vc.modules import VC
        vc = VC(Config())
        vc.get_vc(model_name)
        pipe = getattr(vc, 'pipeline', None)
        if pipe is not None and hasattr(pipe, 'get_f0'):
            import numpy as _np
            from scipy import signal as _sig
            from infer.rmvpe import RMVPE as _RMVPE
            if not hasattr(pipe, 'model_rmvpe'):
                pipe.model_rmvpe = _RMVPE(f"{os.environ['rmvpe_root']}/rmvpe.pt", is_half=pipe.is_half, device=pipe.device)

            def _singing_get_f0(x, p_len, f0_up_key, f0_method):
                f0_min, f0_max = 50.0, 1100.0
                mel_min = 1127.0 * _np.log(1.0 + f0_min / 700.0)
                mel_max = 1127.0 * _np.log(1.0 + f0_max / 700.0)
                f0 = pipe.model_rmvpe.infer_from_audio(x, thred=0.028).astype(_np.float64)
                idx = _np.where(f0 > 0)[0]
                if idx.size >= 2:
                    for a, b in zip(idx[:-1], idx[1:]):
                        gap = b - a - 1
                        if 0 < gap <= 8 and abs(12.0 * math.log2(f0[b] / f0[a])) <= 4.5:
                            f0[a + 1:b] = _np.linspace(f0[a], f0[b], gap + 2)[1:-1]
                voiced = f0 > 0
                if _np.any(voiced):
                    sm = _sig.medfilt(f0, kernel_size=3)
                    f0 = _np.where(voiced, _np.where(sm > 0, sm, f0), 0.0)
                f0 = (f0 * pow(2.0, f0_up_key / 12.0)).astype(_np.float32)
                f0bak = f0.copy()
                mel = _np.zeros_like(f0)
                pos = f0 > 0
                mel[pos] = _np.clip((1127.0 * _np.log(1.0 + f0[pos] / 700.0) - mel_min) * 254.0 / (mel_max - mel_min) + 1.0, 1.0, 255.0)
                mel[~pos] = 1.0
                return _np.rint(mel).astype(_np.int32), f0bak

            pipe.get_f0 = _singing_get_f0
        if live:
            from pymss import MSSeparator
            separator = MSSeparator(model_type='bs_roformer', model_path=str(model_path), config_path=str(config_path),
                                    device='cuda', logger=logging.Logger('song-separator', logging.CRITICAL + 1),
                                    inference_params=dict(use_amp=True, chunk_size=352800, overlap_size=88200))

    def live_cover(query):
        cached = cache.get_by_query(query)
        if cached is not None:
            return cached
        import numpy as np
        import soundfile as sf
        import torch
        for raw, track_key in song_cover.iter_song_candidates(query, proxy=settings.get('proxy', ''), max_candidates=2):
            cached = cache.get_by_track(track_key)
            if cached is not None:
                cache.bind(query, track_key)
                return cached
            try:
                clip = song_cover.decode_and_select_chorus(raw, clip_seconds=clip_seconds)
            except ValueError:
                continue
            with rvc_context():
                try:
                    stems = separator.separate(clip, pbar=False)
                finally:
                    torch.cuda.empty_cache()
            stems = {name.lower(): samples for name, samples in stems.items()}
            vocal, backing = (stems[name].mean(axis=1) for name in ('vocals', 'instrumental'))
            if not song_cover.has_lead_vocals(vocal, backing, 44100):
                continue
            gate = song_cover.vocal_gate_envelope(vocal, 44100)
            vocal_clean = (vocal * gate).astype(np.float32)
            rmvpe_model = getattr(getattr(vc, 'pipeline', None), 'model_rmvpe', None)
            if rmvpe_model is not None:
                import librosa
                v16 = librosa.resample(vocal_clean, orig_sr=44100, target_sr=16000)
                with rvc_context():
                    f0_vals = rmvpe_model.infer_from_audio(v16, thred=0.05)
                shift, backing_shift = song_cover.compute_harmonic_shifts(vocal_clean, 44100, f0_values=f0_vals)
            else:
                shift, backing_shift = song_cover.compute_harmonic_shifts(vocal_clean, 44100)
            with tempfile.TemporaryDirectory() as temp:
                path = str(Path(temp) / 'vocal.wav')
                sf.write(path, vocal_clean, 44100)
                with rvc_context():
                    _, (rate, samples) = vc.vc_single(0, path, shift, 'rmvpe', str(index) if index_rate > 0 else '',
                                                      index_rate, 0, rms_mix_rate, protect)
            if rate != 48000:
                raise ValueError('voice:format')
            samples = song_cover.shape_converted_vocal(samples, rate, vocal_clean, 44100, gate)
            data = song_cover.mix_cover(samples, rate, backing, 44100, backing_shift, target)
            cache.put(query, track_key, data)
            return data
        raise ValueError('voice:not_found')

    def sing(song_id: str) -> bytes:
        if song_id not in tracks:
            if separator is not None and isinstance(song_id, str) and 1 <= len(song_id.strip()) <= 100:
                with open(os.devnull, 'w') as sink, redirect_stdout(sink), redirect_stderr(sink):
                    return live_cover(song_id.strip())
            raise ValueError('voice:song')
        import numpy as np
        vocal, accompaniment, pitch = tracks[song_id]
        with rvc_context():
            _, (rate, samples) = vc.vc_single(0, str(vocal), pitch, 'rmvpe', str(index) if index_rate > 0 else '',
                                              index_rate, 0, rms_mix_rate, protect)
        if rate is None or samples is None or not 8000 <= rate <= 96000:
            raise ValueError('voice:format')
        samples = np.asarray(samples)
        if samples.ndim != 1 or not samples.size:
            raise ValueError('voice:format')
        if samples.size * 2 + 44 > MAX_AUDIO_BYTES:
            raise ValueError('voice:size')
        if samples.size > rate * MAX_AUDIO_SECONDS:
            raise ValueError('voice:duration')
        if samples.dtype.kind == 'f':
            samples = samples * 32768
        if accompaniment:
            import soundfile as sf
            with sf.SoundFile(accompaniment) as source:
                inst_rate = source.samplerate
                backing = source.read(math.ceil(samples.size * inst_rate / rate), always_2d=True).mean(axis=1)
            if inst_rate != rate and backing.size:
                length = min(samples.size, math.ceil(backing.size * rate / inst_rate))
                backing = np.interp(np.arange(length) * inst_rate / rate, np.arange(backing.size), backing)
            samples = samples.astype(np.float64)
            samples[:backing.size] += backing * (32768 * 10 ** (-4.5 / 20))
            samples /= max(1, np.max(np.abs(samples)) / 32767)
        pcm = master_pcm(np.clip(samples, -32768, 32767).astype('<i2').tobytes(), target, rate, vocal_reverb=not accompaniment)
        result = io.BytesIO()
        with wave.open(result, 'wb') as wav:
            wav.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
            wav.writeframes(pcm)
        return result.getvalue()

    return catalog, sing


def create_app(synthesize=None, *, songs=(), sing=None):
    @asynccontextmanager
    async def lifespan(app):
        if synthesize is None:
            with open(os.devnull, "w", encoding="utf-8") as sink, redirect_stdout(sink), redirect_stderr(sink):
                path = Path(os.environ['VOICE_ENGINE_CONFIG']).resolve()
                function = load_engine(path)
                config = json.loads(path.read_text(encoding='utf-8'))
                if config.get('singing'):
                    app.state.songs, app.state.sing = load_singing(config)
            app.state.worker = SingleFlight(function)
            warmup = await app.state.worker.run((("zh", "你好。今天也请多关照。"),))
            if warmup.status != "ok":
                raise RuntimeError("voice:warmup_failed")
        yield

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.songs, app.state.sing = songs, sing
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

    @app.get('/songs')
    async def catalog():
        return {'songs': list(app.state.songs)}

    @app.post('/sing')
    async def singing(request: Request):
        if app.state.sing is None:
            return JSONResponse({'status': 'unavailable'}, status_code=503)
        payload = bytearray()
        async for chunk in request.stream():
            if len(payload) + len(chunk) > 4096:
                return JSONResponse({'status': 'size'}, status_code=413)
            payload.extend(chunk)
        try:
            data = json.loads(payload)
            if isinstance(data, dict) and set(data) == {'query'} and isinstance(data['query'], str) and 1 <= len(data['query'].strip()) <= 100:
                value = data['query'].strip()
            elif (isinstance(data, dict) and set(data) == {'song_id'} and isinstance(data['song_id'], str)
                  and any(item['song_id'] == data['song_id'] for item in app.state.songs)):
                value = data['song_id']
            else:
                raise ValueError()
        except (ValueError, UnicodeError):
            return JSONResponse({'status': 'input'}, status_code=400)
        result = await app.state.worker.run_call(app.state.sing, value)
        if result.status == 'not_found':
            return JSONResponse({'status': 'not_found'}, status_code=404)
        if result.status != 'ok':
            return JSONResponse({'status': result.status}, status_code=503 if result.status == 'busy' else 502)
        return Response(result.data, media_type='audio/wav')

    return app
