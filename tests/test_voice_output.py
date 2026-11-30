import asyncio
from array import array
import io
import json
import threading
import builtins
import sys
from types import SimpleNamespace
import wave
from dataclasses import replace

import httpx
import pytest

from qq_hermes_bridge import answer_agent, chat_archive, outbound, reply_trace, song_cover, voice_output, voice_service
from test_answer_agent import turn
from test_reply_actions import GROUP, configure_native, targets
from test_direct_reply_inflight import make_at_event


SCRIPT = (("ja", "こんにちは。"), ("ja", "ゆっくり休んでくださいね。"))
SPOKEN = voice_output.script_text(SCRIPT)
WRITTEN = "你好。请好好休息。"
VOICE_CONTROL = {"output_mode": "voice", "voice_script": voice_output.script_payload(SCRIPT), "voice_translation": WRITTEN}


def wav(seconds=0.1, *, rate=16000):
    data = io.BytesIO()
    with wave.open(data, "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(rate)
        stream.writeframes(b"\x01\x00" * int(seconds * rate))
    return data.getvalue()


@pytest.mark.parametrize("gain", [0, 16])
@pytest.mark.parametrize("language", ["zh", "ja", "mixed"])
@pytest.mark.parametrize("span_seconds", [0.1, 15, 30])
@pytest.mark.parametrize("pacing", [None, (1.0, 0.0), (0.9, 0.2)])
def test_engine_discards_unicode_diagnostics_under_ascii_locale(tmp_path, monkeypatch, pacing, span_seconds, language, gain):
    """A later inference must survive a dependency changing the process locale."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(cuda=SimpleNamespace(is_available=lambda: True)))

    class Samples:
        def astype(self, dtype):
            return self

        def tobytes(self):
            return b"\1\0" * int(16000 * span_seconds)

    calls = []

    class Engine:
        def __init__(self, config):
            pass

        def run(self, inputs):
            calls.append(dict(inputs))
            print("串行推理模式已开启")
            yield 16000, Samples()

    monkeypatch.setitem(sys.modules, "GPT_SoVITS.TTS_infer_pack.TTS",
                        SimpleNamespace(TTS=Engine, TTS_Config=lambda value: value))
    real_open = builtins.open

    def ascii_default_open(*args, **kwargs):
        kwargs.setdefault("encoding", "ascii")
        return real_open(*args, **kwargs)

    monkeypatch.setattr(voice_service, "open", ascii_default_open, raising=False)
    asset = tmp_path / "asset"
    asset.touch()
    config = {key: str(asset) for key in ("gpt_weights", "sovits_weights", "bert_path", "hubert_path", "reference_audio")}
    config.update(engine_root=str(tmp_path), version="v2ProPlus", reference_text="invented", reference_language="ja")
    config["output_gain_db"] = gain
    if pacing is not None:
        config.update(speed_factor=pacing[0], leading_silence_seconds=pacing[1])
    target = tmp_path / "config.json"
    target.write_text(json.dumps(config))
    synthesize = voice_service.load_engine(target)
    script = SCRIPT if language == "ja" else (("zh", "你好。"), ("zh", "今天过得怎么样？"))
    if language == "mixed": script = (script[0], SCRIPT[0])
    speed, lead = pacing or (0.85, 0.3)
    if language != "ja": lead = 0.0
    if 2 * span_seconds + lead > 60:
        with pytest.raises(ValueError, match="voice:duration"):
            synthesize(script)
        return
    audio = voice_output.validate_wav(synthesize(script))
    assert audio.status == "ok" and audio.duration == pytest.approx(2 * span_seconds + lead)
    assert [(c["text_lang"], c["text"], c["speed_factor"]) for c in calls] == [
        ("all_" + lang, text, 1.0 if lang == "zh" else speed) for lang, text in script]
    for call, (lang, _) in zip(calls, script):
        if lang == "zh":
            assert not set(call) & {"text_split_method", "batch_size", "parallel_infer", "return_fragment", "streaming_mode", "seed"}
        else:
            assert {k: call[k] for k in ("text_split_method", "batch_size", "parallel_infer", "return_fragment", "streaming_mode", "seed")} == {
                "text_split_method": "cut5", "batch_size": 1, "parallel_infer": False,
                "return_fragment": True, "streaming_mode": False, "seed": 42}
    with wave.open(io.BytesIO(audio.data), "rb") as result:
        assert result.readframes(round(16000 * lead)) == b"\0\0" * round(16000 * lead)
        for lang, _ in script:
            expected = 1 if lang == "zh" else round(10 ** (gain / 20))
            assert result.readframes(int(16000 * span_seconds)) == expected.to_bytes(2, "little") * int(16000 * span_seconds)


def test_gain_preserves_lead_in_and_caps_peaks_without_clipping():
    def encode(values):
        data = array("h", values)
        if sys.byteorder != "little":
            data.byteswap()
        return data.tobytes()
    def decode(data):
        result = array("h")
        result.frombytes(data)
        if sys.byteorder != "little":
            result.byteswap()
        return list(result)
    quiet = encode([0, 0, 1000, -2000, 3000])
    assert voice_service.amplify_pcm(quiet, 0) == quiet
    boosted = decode(voice_service.amplify_pcm(quiet, 6))
    assert boosted[:2] == [0, 0]
    assert boosted[2:] == [1995, -3991, 5986]
    loud = decode(voice_service.amplify_pcm(encode([0, 15000, -30000]), 6))
    assert max(abs(value) for value in loud) <= int(32767 * 10 ** (-1 / 20))
    assert loud[0] == 0 and loud[1] > 0 and loud[2] < 0
    assert voice_service.amplify_pcm(encode([0, 0]), 6) == encode([0, 0])


def test_limiter_preserves_requested_gain_away_from_loud_transients():
    # A distant transient must not turn down the entire utterance.
    samples = array("h", [1000] * 8000 + [30000] + [1000] * 8000)
    if sys.byteorder != "little":
        samples.byteswap()
    output = array("h")
    output.frombytes(voice_service.amplify_pcm(samples.tobytes(), 16, 8000))
    if sys.byteorder != "little":
        output.byteswap()
    assert len(output) == len(samples)
    assert output[0] == output[-1] == round(1000 * 10 ** (16 / 20))
    assert max(abs(value) for value in output) <= int(32767 * 10 ** (-1 / 20))
    # Both sides of the transient are attenuated, with gradual attack/recovery.
    assert output[7999] < output[7900] < output[7000]
    assert output[8001] < output[8100] < output[15000]
    for bad_gain in (float("nan"), float("inf"), -1, 25):
        with pytest.raises(ValueError):
            voice_service.amplify_pcm(samples.tobytes(), bad_gain, 8000)


@pytest.mark.parametrize("url", ["https://example.test", "http://localhost:9880", "http://127.0.0.1:9880/path", "http://u:p@127.0.0.1", "http://127.0.0.1/?a=b", "http://127.0.0.1:bad", "http://127.0.0.1:65536"])
def test_settings_reject_nonlocal_or_ambiguous_endpoint(url):
    assert not voice_output.Settings.from_env({"VOICE_OUTPUT_ENABLED": "true", "VOICE_OUTPUT_URL": url}).enabled


def test_wav_validation_rejects_truncated_long_and_non_audio():
    assert voice_output.validate_wav(wav()).status == "ok"
    assert voice_output.validate_wav(wav()[:-4]).status == "format"
    assert voice_output.validate_wav(wav(30.001)).status == "ok"
    assert voice_output.validate_wav(wav(60.001)).status == "duration"
    assert voice_output.validate_wav(b"not audio").status == "format"


@pytest.mark.parametrize("status,body,expected", [(200, wav(), "ok"), (200, b"invalid", "format"), (503, b"private failure", "busy"), (302, b"", "unavailable")])
def test_client_status_and_exact_payload(status, body, expected):
    def handler(request):
        assert json.loads(request.content) == {"segments": voice_output.script_payload(SCRIPT)}
        return httpx.Response(status, content=body)
    client = voice_output.Client(voice_output.Settings(), transport=httpx.MockTransport(handler))
    result = asyncio.run(client.synthesize(SCRIPT))
    assert result.status == expected and "invented" not in repr(result)
    assert not client.busy


def test_service_cancellation_keeps_gpu_slot_and_rejects_control_fields():
    entered, release = threading.Event(), threading.Event()
    def synthesize(text):
        entered.set()
        release.wait(5)
        return wav()
    async def run():
        worker = voice_service.SingleFlight(synthesize)
        first = asyncio.create_task(worker.run("first"))
        try:
            await asyncio.to_thread(entered.wait, 2)
            first.cancel()
            with pytest.raises(asyncio.CancelledError):
                await first
            assert (await worker.run("second")).status == "busy"
        finally:
            release.set()
        assert (await worker.pending).status == "ok"
        app = voice_service.create_app(lambda text: wav())
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://local") as client:
            assert (await client.post("/tts", json={"text": "hello", "ref_audio_path": "/secret"})).status_code == 400
            response = await client.post("/tts", json={"segments": voice_output.script_payload(SCRIPT)})
            assert voice_output.validate_wav(response.content).status == "ok"
            assert (await client.post("/tts", content=b"x" * 32769)).status_code == 413
    asyncio.run(run())


def test_scoped_control_schema_and_validation():
    selected = targets()
    plain = selected.control_schemas()
    voice = selected.control_schemas(voice_enabled=True)
    assert "output_mode" not in plain[1]["function"]["parameters"]["properties"]
    assert "output_mode" in voice[1]["function"]["parameters"]["properties"]
    script_schema = voice[1]["function"]["parameters"]["properties"]["voice_script"]
    assert script_schema["items"]["properties"]["language"]["enum"] == ["zh", "ja"]
    assert selected.resolve_control({"output_mode": "voice"}) is None
    result = selected.resolve_control(VOICE_CONTROL, voice_enabled=True)
    assert result.output_mode == "voice" and result.action == "speak"
    assert selected.resolve_control({"output_mode": True}, voice_enabled=True) is None
    assert selected.resolve_control({}, result, voice_enabled=True).output_mode == "voice"
    assert selected.resolve_control({"addressed_to_me": False, "output_mode": "voice"},
        participation_pending=True, voice_enabled=True).action == "silence"


def test_voice_selection_in_answer_loop_and_no_extra_classifier():
    async def run():
        seen = []
        async def complete(session, tools, *args):
            seen.append(tools)
            return turn(WRITTEN, calls=[("choose_delivery", VOICE_CONTROL)])
        async def execute(*args):
            raise AssertionError("unexpected tool")
        result = await answer_agent.run([{"role": "user", "content": "请用语音回答"}], tools=[],
            complete=complete, execute=execute, accept=bool, repair=lambda _: "repair",
            targets=targets(make_at_event(message_id=51)), reply_required=True, voice_enabled=True)
        assert result.text == WRITTEN and result.delivery.voice_script == SCRIPT and len(seen) == 1
    asyncio.run(run())


def test_script_can_be_selected_after_participation_without_changing_recipient():
    async def run():
        responses = iter([
            turn("", calls=[("choose_delivery", {})]),
            turn(WRITTEN, calls=[("choose_delivery", VOICE_CONTROL)]),
        ])
        async def complete(*args):
            return next(responses)
        async def execute(*args):
            raise AssertionError("unexpected tool")
        result = await answer_agent.run([{"role": "user", "content": "请用语音回答"}], tools=[],
            complete=complete, execute=execute, accept=bool, repair=lambda _: "repair",
            targets=targets(make_at_event()), reply_required=True, voice_enabled=True)
        assert result.text == WRITTEN and result.delivery.voice_script == SCRIPT
    asyncio.run(run())


@pytest.mark.parametrize("value", [
    [], [{"language": "en", "text": "hello"}], [{"language": "ja", "text": "Python"}],
    [{"language": "ja", "text": "한국어"}], [{"language": "ja", "text": "こんにちは。", "path": "/tmp/a"}],
    [{"language": "ja", "text": " "}], [{"language": "ja", "text": "あ" * 4001}],
    [{"language": "ja", "text": "あ" * 2001}, {"language": "ja", "text": "あ" * 2000}],
    [{"language": "zh", "text": "한국어"}],
])
def test_only_bounded_supported_scripts_are_accepted(value):
    assert not voice_output.parse_script(value)
    assert targets().resolve_control({"output_mode": "voice", "voice_script": value}, voice_enabled=True) is None


def test_service_rejects_old_text_api_and_unsupported_language_before_worker():
    seen = []
    def synthesize(script):
        seen.append(script)
        return wav()
    async def run():
        app = voice_service.create_app(synthesize)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://local") as client:
            for data in ({"text": "你好"}, {"segments": [{"language": "en", "text": "hello"}]},
                         {"segments": [{"language": "invalid", "text": "你好"}]}):
                assert (await client.post("/tts", json=data)).status_code == 400
            assert not seen
            assert (await client.post("/tts", json={"segments": voice_output.script_payload(SCRIPT)})).status_code == 200
            assert seen == [SCRIPT]
    asyncio.run(run())


def test_audio_dedup_and_trace_redaction():
    one = voice_output.validate_wav(wav()).segments()
    two = voice_output.validate_wav(wav(0.2)).segments()
    assert outbound.outbound_key(one) != outbound.outbound_key(two)
    assert outbound.outbound_key(one, scope="a") != outbound.outbound_key(one, scope="b")
    assert "base64" not in json.dumps(reply_trace.Store()._clean({"message": one}))


@pytest.mark.parametrize("mode", ["ok", "busy", "recalled", "disabled", "rejected", "uncertain", "edited", "guard_rejected"])
def test_runtime_voice_delivery_and_fallback(monkeypatch, mode):
    bridge = configure_native(monkeypatch)
    event = {**make_at_event(message_id=51), "_speak_command": True}
    selected = targets(event)
    bridge.VOICE_OUTPUT_SETTINGS = voice_output.Settings(True, frozenset({GROUP}))
    monkeypatch.setattr(bridge, "group_access_enabled", lambda group: True)
    if mode == "edited":
        monkeypatch.setattr(bridge, "finalize_direct_reply", lambda text: "已经修改。")
    if mode == "guard_rejected":
        review = bridge.review_generated_reply
        monkeypatch.setattr(bridge, "review_generated_reply", lambda text: "" if text == SPOKEN else review(text))
    async def complete(*args, **kwargs):
        return turn(WRITTEN, calls=[("choose_delivery", VOICE_CONTROL)])
    async def synthesize(script):
        assert mode not in {"edited", "guard_rejected"}
        assert script == SCRIPT
        if mode == "recalled":
            bridge._reply_trace_epochs[GROUP] = bridge._reply_trace_epochs.get(GROUP, 0) + 1
        if mode == "disabled":
            bridge.VOICE_OUTPUT_SETTINGS = voice_output.Settings()
        return voice_output.Audio("busy") if mode == "busy" else voice_output.validate_wav(wav())
    sent, transcripts = [], []
    async def send(group, message):
        sent.append(message)
        transcripts.append(voice_output.ARCHIVE_TRANSCRIPT.get())
        if len(sent) == 1 and mode in {"rejected", "uncertain"}:
            return {"status": "failed", "retcode": 1} if mode == "rejected" else {"error": "TimeoutError"}
        return {"status": "ok", "data": {"message_id": 61}}
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge.VOICE_OUTPUT_CLIENT, "synthesize", synthesize)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, {"event": event,
        "user_text": "请用语音回答", "trigger": "at", "_reply_action_targets": selected}))
    assert voice_output.ARCHIVE_TRANSCRIPT.get() is None
    if mode in {"recalled", "disabled"}:
        assert not sent and not result.get("replied")
    elif mode == "uncertain":
        assert len(sent) == 1 and not result.get("replied")
    else:
        assert result["replied"]
        assert len(sent) == (2 if mode == "rejected" else 1)
        assert sent[-1][0]["type"] == ("text" if mode in {"busy", "rejected", "edited", "guard_rejected"} else "record")
        assert transcripts[-1] == (None if mode in {"busy", "rejected", "edited", "guard_rejected"} else (GROUP, SPOKEN))
        expected = "已经修改。" if mode == "edited" else WRITTEN if mode == "guard_rejected" else SPOKEN
        assert bridge.recent_messages_for_group(GROUP)[-1]["text"] == expected


def test_archive_retains_synthesis_text_without_audio(tmp_path):
    config = chat_archive.config_from_values("true", "jsonl", str(tmp_path / "archive"), "12000")
    service = chat_archive.ChatArchive(config)
    message = voice_output.validate_wav(wav()).segments()
    assert service.archive_outbound(101, 999, message, {"data": {"message_id": 17}},
        synthesis_text="你好。") == "stored"
    rows = list((tmp_path / "archive").rglob("*.jsonl"))
    data = json.loads(rows[0].read_text())
    assert data["segment_types"] == ["record"] and "你好。" in data["text"]
    assert data["message_id"] == "17" and "base64" not in rows[0].read_text()


def test_voice_missing_receipt_does_not_archive_or_count_as_success(monkeypatch):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "ONEBOT_REVERSE_WS_ENABLED", True)
    async def call(*args, **kwargs):
        return {"status": "ok", "data": {}}
    monkeypatch.setattr(bridge.ONEBOT_REVERSE_WS, "call", call)
    stored = []
    monkeypatch.setattr(bridge, "archive_outbound_message", lambda *args: stored.append(args))
    async def run():
        token = voice_output.ARCHIVE_TRANSCRIPT.set((GROUP, "你好。"))
        try:
            response = await bridge.send_group_msg(GROUP, voice_output.validate_wav(wav()).segments())
        finally:
            voice_output.ARCHIVE_TRANSCRIPT.reset(token)
        assert response == {"error": "voice_receipt_missing"} and not stored
    asyncio.run(run())


def test_restricted_voice_scope_excludes_other_groups_and_private_but_allows_controller(monkeypatch):
    bridge = configure_native(monkeypatch)
    bridge.VOICE_OUTPUT_SETTINGS = voice_output.Settings(True, frozenset({GROUP}))
    monkeypatch.setattr(bridge, "group_access_enabled", lambda _: True)
    event = make_at_event()
    assert not bridge.voice_output_active(event)
    event["_speak_command"] = True
    assert bridge.voice_output_active(event)
    assert not bridge.voice_output_active({**event, "group_id": GROUP + 1})
    assert not bridge.voice_output_active({**event, "message_type": "private"})
    monkeypatch.setattr(bridge, "CONVERSATION_VIEW_ENABLED", True)
    monkeypatch.setattr(bridge, "CONVERSATION_VIEW_TEST_GROUP_ID", GROUP)
    assert bridge.voice_output_active(event)


def test_client_timeout_does_not_leak_busy_slot():
    async def handler(request):
        await asyncio.sleep(1)
        return httpx.Response(200, content=wav())
    client = voice_output.Client(voice_output.Settings(timeout=0.01), transport=httpx.MockTransport(handler))
    assert asyncio.run(client.synthesize(SCRIPT)).status == "timeout"
    assert not client.busy


def test_translation_is_required_paired_and_cleared_for_text():
    selected = targets()
    delivery = selected.resolve_control(VOICE_CONTROL, voice_enabled=True)
    assert delivery.voice_translation == WRITTEN
    assert selected.resolve_control({k: v for k, v in VOICE_CONTROL.items() if k != 'voice_translation'}, voice_enabled=True) is None
    assert selected.resolve_control({'voice_script': [{'language': 'ja', 'text': 'おやすみ。'}]}, delivery, voice_enabled=True) is None
    revised = selected.resolve_control({'voice_script': [{'language': 'ja', 'text': 'おやすみ。'}], 'voice_translation': '晚安。'}, delivery, voice_enabled=True)
    assert revised.voice_translation == '晚安。'
    assert selected.resolve_control({}, revised, voice_enabled=True) == revised
    text = selected.resolve_control({'output_mode': 'text'}, revised, voice_enabled=True)
    assert text.voice_script == () and text.voice_translation == ''
    assert selected.resolve_control({'voice_translation': '中文'}, voice_enabled=False) is None


@pytest.mark.parametrize('seconds,accepted', [(30.001, True), (45, True), (59.999, True), (60, True), (60.001, False)])
def test_sixty_second_limit_at_client_and_service(seconds, accepted):
    async def run():
        data = wav(seconds)
        worker = voice_service.SingleFlight(lambda script: data)
        assert ((await worker.run(SCRIPT)).status == 'ok') == accepted
        client = voice_output.Client(voice_output.Settings(), transport=httpx.MockTransport(
            lambda request: httpx.Response(200, content=data)))
        assert ((await client.synthesize(SCRIPT)).status == 'ok') == accepted
    asyncio.run(run())


@pytest.mark.parametrize('rate', [8000, 32000, 96000])
def test_full_duration_fits_byte_limit_at_supported_sample_rates(rate):
    result = voice_output.validate_wav(wav(60, rate=rate))
    assert result.status == 'ok' and result.duration == 60


@pytest.mark.parametrize('failure,status', [
    ('voice:duration', 'duration'), ('voice:size', 'size'), ('private failure text', 'failed')])
def test_service_error_survives_http_without_private_diagnostics(failure, status):
    def synthesize(script):
        raise ValueError(failure)
    async def run():
        client = voice_output.Client(voice_output.Settings(),
            transport=httpx.ASGITransport(app=voice_service.create_app(synthesize)))
        result = await client.synthesize(SCRIPT)
        assert result.status == status
        assert failure not in repr(result)
    asyncio.run(run())


@pytest.mark.parametrize('initial_control', [None, {'output_mode': 'text'},
    {'output_mode': 'voice', 'voice_script': voice_output.script_payload(SCRIPT)}])
def test_missing_voice_completion_repaired_with_retained_evidence(initial_control):
    async def run():
        seen, executed = [], []
        responses = iter([
            turn(calls=[('search_history', {'query': 'invented', 'limit': 1})]),
            turn(WRITTEN, calls=[] if initial_control is None else [('choose_delivery', initial_control)]),
            turn(WRITTEN, calls=[('choose_delivery', VOICE_CONTROL)]),
        ])
        async def complete(session, tools, allowed, *args):
            seen.append((json.loads(json.dumps(session)), tools, allowed))
            return next(responses)
        async def execute(name, args, timeout):
            executed.append(name)
            return 'invented retained evidence'
        result = await answer_agent.run([{'role':'user','content':'/speak 测试'}],
            tools=answer_agent.TOOLS, complete=complete, execute=execute, accept=bool,
            repair=lambda _: 'repair', targets=targets(make_at_event()), reply_required=True,
            voice_enabled=True, max_rounds=4)
        assert result.text == WRITTEN and result.delivery.voice_script == SCRIPT
        assert result.delivery.voice_translation == WRITTEN and result.rounds == 3
        assert executed == ['search_history']
        session, schemas, allowed = seen[-1]
        assert allowed and [s['function']['name'] for s in schemas] == ['choose_delivery']
        assert any('invented retained evidence' in str(m.get('content')) for m in session)
        assert any(voice_output.COMPLETION_REMINDER in str(m.get('content')) for m in session)
    asyncio.run(run())


def test_missing_voice_completion_has_one_repair_and_never_returns_plain_success():
    async def run():
        seen=[]
        async def complete(*args):
            seen.append(1)
            return turn(WRITTEN)
        async def execute(*args):
            pytest.fail('no retrieval expected')
        result = await answer_agent.run([], tools=[], complete=complete, execute=execute,
            accept=bool, repair=lambda _: 'repair', targets=targets(make_at_event()),
            reply_required=True, voice_enabled=True, max_rounds=6)
        assert len(seen) == 2 and not result.text and result.reason == 'voice_delivery_missing'
    asyncio.run(run())


def test_missing_voice_on_last_round_does_not_extend_round_budget():
    async def run():
        seen=[]
        async def complete(*args):
            seen.append(1)
            return (turn(calls=[('search_history', {'query':'invented','limit':1})])
                    if len(seen)==1 else turn(WRITTEN))
        async def execute(*args): return 'retained fact'
        result = await answer_agent.run([], tools=answer_agent.TOOLS, complete=complete,
            execute=execute, accept=bool, repair=lambda _: 'repair', targets=targets(make_at_event()),
            reply_required=True, voice_enabled=True, max_rounds=2)
        assert len(seen)==2 and not result.text and result.reason=='voice_delivery_missing'
    asyncio.run(run())


def test_voice_control_survives_existing_final_wrapup_after_stale_retrieval():
    async def run():
        seen=[]
        async def complete(session, schemas, allowed, *args):
            seen.append((schemas,allowed))
            if len(seen)<3:
                return turn(calls=[('search_history', {'query':'invented','limit':1})])
            assert [s['function']['name'] for s in schemas] == ['choose_delivery'] and allowed
            return turn(WRITTEN,calls=[('choose_delivery',VOICE_CONTROL)])
        async def execute(*args):return 'retained fact'
        result=await answer_agent.run([],tools=answer_agent.TOOLS,complete=complete,execute=execute,
            accept=bool,repair=lambda _:'repair',targets=targets(make_at_event()),
            reply_required=True,voice_enabled=True,max_rounds=2)
        assert len(seen)==3 and result.delivery.voice_script==SCRIPT
    asyncio.run(run())


def test_language_profiles_are_independent_and_legacy_values_apply_only_to_japanese():
    config = {"speed_factor": 0.9, "leading_silence_seconds": 0.4, "output_gain_db": 12}
    zh, lead, gain = voice_service.language_parameters(config, "zh")
    assert (zh, lead, gain) == ({"speed_factor": 1.0}, 0.0, 0.0)
    ja, lead, gain = voice_service.language_parameters(config, "ja")
    assert (ja["speed_factor"], lead, gain, ja["seed"]) == (0.9, 0.4, 12, 42)
    config["language_profiles"] = {"zh": {"speed_factor": 1.1}, "ja": {"speed_factor": 0.85}}
    assert voice_service.language_parameters(config, "zh") == ({"speed_factor": 1.1}, 0.0, 0.0)
    assert voice_service.language_parameters(config, "ja")[0]["speed_factor"] == 0.85


@pytest.mark.parametrize("key,value", [("speed_factor", 0), ("speed_factor", float("nan")),
    ("leading_silence_seconds", -1), ("output_gain_db", 25)])
def test_language_profile_rejects_invalid_parameters(key, value):
    with pytest.raises(ValueError):
        voice_service.language_parameters({"language_profiles": {"zh": {key: value}}}, "zh")


def test_master_pcm_uses_active_frames_and_preserves_headroom():
    import numpy as np
    rate = 16000
    tone = 1600 * np.sin(2 * np.pi * 440 * np.arange(rate) / rate)
    samples = np.concatenate((np.zeros(2 * rate), tone, np.zeros(rate))).astype('<i2')
    dry = voice_service.master_pcm(samples.tobytes(), -18, rate)
    active = np.frombuffer(dry, '<i2')[2 * rate:3 * rate].astype(float) / 32768
    assert 20 * np.log10(np.sqrt(np.mean(active ** 2))) == pytest.approx(-18, abs=0.1)
    samples[2 * rate] = 32767
    mastered = voice_service.master_pcm(samples.tobytes(), -18, rate)
    assert len(mastered) == samples.nbytes
    assert 0.8 <= np.max(np.abs(np.frombuffer(mastered, '<i2').astype(float))) / 32768 <= 10 ** (-1 / 20)
    assert voice_service.master_pcm(b'', -18) == b''


@pytest.mark.parametrize('key,value', [('batch_size', True), ('parallel_infer', 1), ('fragment_interval', -0.1),
    ('text_lang', 'en'), ('text_split_method', 'cut6'), ('temperature', float('nan')), ('top_p', float('inf')),
    ('top_k', 12.0), ('seed', False), ('repetition_penalty', 2.1)])
def test_extended_profile_rejects_invalid_values(key, value):
    with pytest.raises(ValueError, match='voice:profile'):
        voice_service.language_parameters({'language_profiles': {'zh': {key: value}}}, 'zh')


def test_long_chinese_span_changes_only_its_own_split(tmp_path, monkeypatch):
    import numpy as np
    calls = []
    class Engine:
        def run(self, inputs):
            calls.append(inputs)
            yield 32000, np.zeros(1600, dtype='<i2')
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, 'path', list(sys.path))
    monkeypatch.setitem(sys.modules, 'torch', SimpleNamespace(cuda=SimpleNamespace(is_available=lambda: True)))
    monkeypatch.setitem(sys.modules, 'GPT_SoVITS.TTS_infer_pack.TTS', SimpleNamespace(TTS=lambda _: Engine(), TTS_Config=dict))
    profile = dict(text_lang='zh', text_split_method='cut0', temperature=0.72, top_p=0.85, top_k=12, fragment_interval=0)
    config = dict.fromkeys(('engine_root', 'bert_path', 'hubert_path', 'sovits_weights', 'gpt_weights', 'reference_audio'), str(tmp_path))
    config.update(version='v2', reference_language='ja', reference_text='あ', language_profiles={'zh': profile}, target_rms_db=-18)
    path = tmp_path / 'config.json'
    path.write_text(json.dumps(config))
    render = voice_service.load_engine(path)
    assert voice_output.validate_wav(render((('zh', '好' * 121), ('zh', '好' * 120)))).status == 'ok'
    assert {key: calls[1][key] for key in profile} == profile
    assert {key: calls[0][key] for key in profile} == {**profile, 'text_split_method': 'cut3', 'fragment_interval': 0.14}


def test_rvc_singing_namespace_restoration(tmp_path, monkeypatch):
    import os
    from pathlib import Path
    assert voice_service.load_singing({}) is None
    asset = tmp_path / 'asset'
    asset.touch()
    assert voice_service.load_singing({'singing': dict(rvc_root=str(tmp_path), index_path=str(asset), model_name='local.pth')}) is None
    previous = SimpleNamespace()
    monkeypatch.setitem(sys.modules, 'tools', previous)
    cwd, paths, argv = Path.cwd(), sys.path[:], sys.argv
    for key in ('weight_root', 'index_root', 'outside_index_root', 'rmvpe_root', 'TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD', 'RVC_CUDA_GRAPH'):
        monkeypatch.delenv(key, raising=False)
    class Converter:
        def __init__(self, config):
            assert sys.argv == argv[:1] and sys.path[0] == str(tmp_path) and 'tools' not in sys.modules
        def get_vc(self, name):
            assert name == 'local.pth' and os.environ['weight_root'] == str(tmp_path / 'assets/weights')
    class Separator:
        def __init__(self, **kwargs):
            assert Path.cwd() == tmp_path and 'tools' not in sys.modules
    real_import = builtins.__import__
    def rvc_import(name, *args, **kwargs):
        if name == 'configs.config': return SimpleNamespace(Config=dict)
        if name == 'infer.vc.modules': return SimpleNamespace(VC=Converter)
        if name == 'pymss': return SimpleNamespace(MSSeparator=Separator)
        return real_import(name, *args, **kwargs)
    monkeypatch.setattr(builtins, '__import__', rvc_import)
    sing = voice_service.load_singing({'singing': dict(
        rvc_root=str(tmp_path), index_path=str(asset), model_name='local.pth',
        separator_model=str(asset), separator_config=str(asset), cache_dir=str(tmp_path / 'cache'),
    )})
    assert callable(sing)
    with pytest.raises(ValueError, match='voice:not_found'):
        sing('   ')
    assert Path.cwd() == cwd and sys.path == paths and sys.argv is argv and sys.modules['tools'] is previous


def test_singing_endpoints_share_speech_worker_and_validate_requests():
    started, release = threading.Event(), threading.Event()
    def sing(query):
        if query == 'missing':
            raise ValueError('voice:not_found')
        assert query == '晴天 周杰伦'
        started.set()
        assert release.wait(5)
        return wav(rate=48000)
    async def run():
        app = voice_service.create_app(lambda _: wav(), sing=sing)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://local') as client:
            assert (await client.get('/songs')).status_code == 404
            for payload in ({'song_id': 'test_song'}, {'song_id': 1}, {'query': ' '}, {'query': 'a' * 101}, {'query': 'a', 'song_id': 'b'}):
                assert (await client.post('/sing', json=payload)).status_code == 400
            assert (await client.post('/sing', content=b' ' * 4097)).status_code == 413
            missing = await client.post('/sing', json={'query': 'missing'})
            assert missing.status_code == 404 and missing.json() == {'status': 'not_found'}
            singing = asyncio.create_task(client.post('/sing', json={'query': ' 晴天 周杰伦 '}))
            try:
                assert await asyncio.to_thread(started.wait, 2)
                busy = await client.post('/tts', json={'segments': voice_output.script_payload(SCRIPT)})
                assert busy.status_code == 503 and busy.json() == {'status': 'busy'}
            finally:
                release.set()
            assert (await singing).content == wav(rate=48000)
            app.state.sing = None
            assert (await client.post('/sing', json={'query': '晴天 周杰伦'})).json() == {'status': 'unavailable'}
    asyncio.run(run())


def test_sing_client_validation_cancellation_and_audio_check():
    calls = []
    def handle(request):
        calls.append(json.loads(request.content))
        return httpx.Response(200, content=wav() if len(calls) == 1 else b'invalid')
    async def run():
        transport = httpx.MockTransport(handle)
        assert (await voice_output.Client(voice_output.Settings(), transport=transport).sing('晴天')).status == 'unavailable'
        assert not calls
        client = voice_output.Client(voice_output.Settings(enabled=True), transport=transport)
        assert (await client.sing('   ')).status == 'input'
        assert (await client.sing('晴天', available=lambda: False)).status == 'cancelled'
        assert (await client.sing(' 晴天 ')).data == wav()
        assert (await client.sing_query('晴天')).status == 'format'
        assert calls == [{'query': '晴天'}, {'query': '晴天'}]
    asyncio.run(run())


@pytest.mark.parametrize('intro', ['', '我找下伴奏唱给你听～'])
def test_sing_song_single_round_and_standalone_record(monkeypatch, intro):
    from test_text_sending import scenario
    query = '晴天 周杰伦'
    label = f'[唱歌：{query}]'
    transcripts = []
    def setup(bridge):
        async def sing(value, *, available):
            assert available() and len(transcripts) == bool(intro)
            if value == 'missing':
                return voice_output.Audio('not_found')
            assert value == query
            return voice_output.validate_wav(wav(rate=48000))
        monkeypatch.setattr(bridge, 'speak_tool_active', lambda _: True)
        monkeypatch.setattr(bridge.VOICE_OUTPUT_CLIENT, 'sing', sing)
    def transport(index):
        transcripts.append(voice_output.ARCHIVE_TRANSCRIPT.get())
        return {'status': 'ok', 'retcode': 0, 'data': {'message_id': 600 + index}}
    args = {'query': query, 'text': intro, 'reply_to': 'm1'}
    bridge, result, sent, seen, _, _ = scenario(monkeypatch, [turn(calls=[('sing_song', args)])], setup=setup, transport=transport)
    assert result['replied'] and len(seen) == 1 and '可用唱歌曲目目录' not in str(seen[0][0])
    assert len(sent) == 2 + bool(intro)
    audio_idx = int(bool(intro))
    assert sent[audio_idx] == voice_output.validate_wav(wav(rate=48000)).segments()
    assert sent[-1] == [{'type': 'reply', 'data': {'id': '51'}}, {'type': 'text', 'data': {'text': query}}]
    if intro:
        assert [part['type'] for part in sent[0]] == ['reply', 'text'] and transcripts[0] is None
    assert transcripts[audio_idx] == (GROUP, label) and transcripts[-1] is None
    assert [m['text'] for m in list(bridge.recent_messages_for_group(GROUP))[-2:]] == [label, query]
    transcripts.clear()
    _, _, sent, seen, _, _ = scenario(monkeypatch, [turn(calls=[('sing_song', {**args, 'query': 'missing'})]), turn('没有这首歌。')], setup=setup, transport=transport)
    if intro:
        assert len(seen) == 1 and '没找到这首歌的可用音源' in str(sent[-1])
    else:
        assert 'not_found' in str(seen[1][0])
    assert not any('record' in str(message) for message in sent)


def test_sing_song_quotes_requesting_message_with_formatted_title_and_artist(monkeypatch):
    from test_text_sending import scenario
    from qq_hermes_bridge import media_commands_runtime
    assert media_commands_runtime._format_song_caption('《晴天》 周杰伦') == '《晴天》 - 周杰伦'
    assert media_commands_runtime._format_song_caption('周杰伦 《晴天》') == '《晴天》 - 周杰伦'
    assert media_commands_runtime._format_song_caption('《晴天》 - 周杰伦') == '《晴天》 - 周杰伦'
    assert media_commands_runtime._format_song_caption('《桑塔露琪亚》') == '《桑塔露琪亚》'
    assert media_commands_runtime._format_song_caption('晴天 周杰伦') == '晴天 周杰伦'

    def setup(bridge):
        async def sing(value, *, available):
            return voice_output.validate_wav(wav(rate=48000))
        monkeypatch.setattr(bridge, 'speak_tool_active', lambda _: True)
        monkeypatch.setattr(bridge.VOICE_OUTPUT_CLIENT, 'sing', sing)

    def transport(index):
        return {'status': 'ok', 'retcode': 0, 'data': {'message_id': 700 + index}}

    _, result, sent, _, _, _ = scenario(
        monkeypatch,
        [turn(calls=[('sing_song', {'query': '《アイロニ》 鹿乃'})])],
        setup=setup,
        transport=transport,
    )
    assert result['replied'] and len(sent) == 2
    assert sent[0] == voice_output.validate_wav(wav(rate=48000)).segments()
    assert sent[1] == [{'type': 'reply', 'data': {'id': '51'}}, {'type': 'text', 'data': {'text': '《アイロニ》 - 鹿乃'}}]


def test_song_cache_tracks_aliases_and_evicts_oldest(tmp_path):
    directory = tmp_path / 'cache'
    cache = song_cover.SongCache(directory)
    for number in range(40):
        cache.put(f'Song {number}', f'yt:{number}', bytes([number]))
    assert cache.get_by_query(' song   0 ') == b'\0'
    cache.bind('alias', 'yt:1')
    assert cache.get_by_track('yt:1') == b'\1'
    cache.put('Song 40', 'yt:40', b'new')
    cache = song_cover.SongCache(directory)
    assert cache.get_by_query('Alias') == cache.get_by_query('Song 1') == b'\1'
    assert cache.get_by_track('yt:2') is None and cache.get_by_query('Song 2') is None
    assert len(list(directory.glob('*.wav'))) == 40 and directory.stat().st_mode & 0o777 == 0o700
    raw_index = (directory / 'index.json').read_text()
    assert 'Song' not in raw_index and 'yt:' not in raw_index


def test_live_worker_renders_once_for_query_and_track_aliases(tmp_path, monkeypatch, capsys):
    pytest.importorskip('librosa')
    import numpy as np
    import soundfile as sf
    calls = []
    t = np.arange(6 * 44100, dtype='float32') / 44100
    tone = 0.15 * np.sin(2 * np.pi * 330 * t)
    source = np.stack((tone, tone * 0.5), axis=0)
    class Separator:
        def __init__(self, **kwargs):
            assert kwargs['device'] == 'cuda' and kwargs['model_type'] == 'bs_roformer'
            assert kwargs['inference_params'] == dict(use_amp=True, chunk_size=352800, overlap_size=88200)
            assert str(tmp_path / 'tools') in sys.path
        def separate(self, clip, pbar):
            assert clip is source and not pbar
            calls.append('separate')
            return {'Vocals': np.stack((tone, tone), axis=1), 'Instrumental': np.stack((tone * 0.4, tone * 0.4), axis=1)}
    class Converter:
        def __init__(self, config): pass
        def get_vc(self, name): assert name == 'roxy.pth'
        def vc_single(self, speaker, path, *params):
            assert sf.info(path).samplerate == 44100 and sf.info(path).channels == 1
            assert params == (7, 'rmvpe', str(tmp_path / 'asset'), .12, 0, 1.0, .35)
            calls.append('convert')
            return 'ok', (48000, np.zeros(48000, dtype='<i2'))
    def candidates(query, *, proxy='', max_candidates=2):
        print(query, file=sys.stderr)
        assert proxy == 'test-proxy'
        calls.append('fetch')
        yield b'source', 'bili:BV1BZbSzZEGT'
    def mix(samples, rate, backing, source_rate, shift, target):
        assert (len(samples), rate, backing.shape, source_rate, shift, target) == (48000, 48000, (6 * 44100,), 44100, -5, -18.0)
        calls.append('mix')
        return wav(rate=48000)
    monkeypatch.setattr(song_cover, 'iter_song_candidates', candidates)
    monkeypatch.setattr(song_cover, 'decode_and_select_chorus', lambda raw, *, clip_seconds: source)
    monkeypatch.setattr(song_cover, 'compute_harmonic_shifts', lambda samples, rate: (7, -5))
    monkeypatch.setattr(song_cover, 'mix_cover', mix)
    monkeypatch.setitem(sys.modules, 'torch', SimpleNamespace(cuda=SimpleNamespace(empty_cache=lambda: calls.append('clear'))))
    real_import = builtins.__import__
    def modules(name, *args, **kwargs):
        if name == 'configs.config': return SimpleNamespace(Config=dict)
        if name == 'infer.vc.modules': return SimpleNamespace(VC=Converter)
        if name == 'pymss': return SimpleNamespace(MSSeparator=Separator)
        return real_import(name, *args, **kwargs)
    monkeypatch.setattr(builtins, '__import__', modules)
    for name in ('weight_root', 'index_root', 'outside_index_root', 'rmvpe_root', 'TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD', 'RVC_CUDA_GRAPH'):
        monkeypatch.delenv(name, raising=False)
    asset = tmp_path / 'asset'
    asset.touch()
    sing = voice_service.load_singing({'singing': dict(rvc_root=tmp_path, index_path=asset, model_name='roxy.pth',
        separator_model=asset, separator_config=asset, cache_dir=tmp_path / 'cache', proxy='test-proxy')})
    for query in ('Private Song', ' private  song ', 'private alias', 'PRIVATE ALIAS'):
        assert sing(query) == wav(rate=48000)
    assert calls == ['fetch', 'separate', 'clear', 'convert', 'mix', 'fetch']
    assert capsys.readouterr() == ('', '')


def test_fetch_falls_back_privately_and_blocks_unsafe_redirects(monkeypatch, capsys):
    from urllib import request as urllib_request
    calls = []
    def bili_fail(parsed):
        calls.append('bili')
        print(parsed['raw'])
        raise OSError('bili unavailable')
    def netease_fail(parsed):
        calls.append('netease')
        print(parsed['raw'], file=sys.stderr)
        raise OSError('private source URL')
    def sc_fallback(parsed, proxy):
        calls.append(('sc', proxy))
        yield b'raw', 'sc:42'
    monkeypatch.setattr(song_cover, '_bili_search', bili_fail)
    monkeypatch.setattr(song_cover, '_netease_search', netease_fail)
    monkeypatch.setattr(song_cover, '_soundcloud_candidates', sc_fallback)
    assert list(song_cover.iter_song_candidates('private title', proxy='proxy')) == [(b'raw', 'sc:42')]
    assert calls == ['bili', 'netease', ('sc', 'proxy')] and capsys.readouterr() == ('', '')
    monkeypatch.setattr(song_cover, '_soundcloud_candidates', lambda *args: iter(()))
    with pytest.raises(ValueError, match='^voice:not_found$'):
        list(song_cover.iter_song_candidates('private title'))

    handler = song_cover._SafeRedirectHandler()
    req = urllib_request.Request('https://music.163.com/song/media/outer/url?id=1.mp3')
    for bad_target in (
        'http://127.0.0.1:9880/health',
        'http://169.254.169.254/latest/meta-data/',
        'ftp://m7.music.126.net/a.mp3',
        'https://evil.example.org/a.mp3',
    ):
        with pytest.raises(ValueError, match='unsafe_redirect'):
            handler.redirect_request(req, None, 302, 'Found', {}, bad_target)
    monkeypatch.setattr(song_cover, '_is_public_host', lambda host, port: True)
    cur = req
    for _ in range(4):
        cur = handler.redirect_request(cur, None, 302, 'Found', {}, 'https://m7.music.126.net/track.mp3')
    with pytest.raises(ValueError, match='redirect_limit'):
        handler.redirect_request(cur, None, 302, 'Found', {}, 'https://m7.music.126.net/track2.mp3')


def test_candidate_score_rejects_wrong_songs_covers_stubs_and_junk():
    hi_res = song_cover.candidate_score(
        '《晴天》 周杰伦',
        title='【𝐇𝐢-𝐑𝐞𝐬<em class="keyword">无损</em>音质】｜《晴天》- 周杰伦',
        artist='VV音乐局',
        duration=270.0,
    )
    assert hi_res is not None and hi_res >= 120
    assert song_cover.candidate_score('《恋爱循环》 花泽香菜', title='恋愛循环', artist='花澤香菜', duration=255.0, structured=True) >= 100

    # Wrong songs by same artist or same title by different artist must be rejected.
    assert song_cover.candidate_score('晴天 周杰伦', title='花海 - 周杰伦', artist='周杰伦', duration=264.0) is None
    assert song_cover.candidate_score('周杰伦 晴天', title='周杰伦 - 花海', artist='周杰伦', duration=264.0) is None
    assert song_cover.candidate_score('See You Again Wiz Khalifa', title='《See You Again》- Tyler, The Creator', duration=181.0) is None

    # NetEase knockoff cover bait & album-spoofing covers must be rejected.
    assert song_cover.candidate_score('晴天 周杰伦', title='晴天 (原唱 周杰伦)', artist='RyaVocal', duration=270.0, structured=True) is None
    assert song_cover.candidate_score('春日影 MyGO', title='春日影', artist='炒饭', extra="BanG Dream! It's MyGO!!!!!", duration=256.0, structured=True) is None

    # Instrumentals, remixes, tutorials, 30s VIP trials, and long compilations must be rejected.
    for bad_title, dur in [
        ('アイドル (Piano Ver.)', 210.0),
        ('Wiz Khalifa - See You Again 电贝司版完整示范(含动态谱)', 228.0),
        ('See You Again (Mike Vallas Remix)', 215.0),
        ('晴天 周杰伦 DJ慢摇版', 220.0),
        ('《晴天》周杰伦-钢琴教程', 240.0),
        ('【周杰伦】50首精选合集 无损音质', 260.0),
        ('晴天 - 周杰伦 (VIP试听)', 30.0),
        ('晴天 - 周杰伦', 45.0),
        ('晴天 - 周杰伦', 600.0),
        ('【4KHDR】周杰伦-晴天 (Movie edit)', 260.0),
        ('【MAD】晴天 周杰伦 催泪混剪', 260.0),
    ]:
        assert song_cover.candidate_score('晴天 周杰伦' if '晴天' in bad_title or '周杰伦' in bad_title else 'See You Again Wiz Khalifa' if 'See' in bad_title else 'アイドル YOASOBI', title=bad_title, artist='周杰伦 YOASOBI Wiz Khalifa', duration=dur) is None
    pure = song_cover.candidate_score('《花に亡霊》 ヨルシカ', title='「Hi-Res无损音质」花に亡霊 - ヨルシカ 无损音质纯享', duration=240.0)
    pv = song_cover.candidate_score('《花に亡霊》 ヨルシカ', title='「花に亡霊」动画PV-【ヨルシカ】✖【想哭的我戴上了猫的面具】', duration=243.0)
    assert pure > pv + 20


def test_vocal_presence_gate_skips_unlabeled_instrumental_and_uses_second_candidate(tmp_path, monkeypatch):
    pytest.importorskip('librosa')
    import numpy as np
    t = np.arange(6 * 44100, dtype='float32') / 44100
    guitar = 0.18 * np.sin(2 * np.pi * 220 * t)
    singing = 0.16 * np.sin(2 * np.pi * 330 * t)
    assert not song_cover.has_lead_vocals(guitar * 0.01, guitar, 44100)
    assert song_cover.has_lead_vocals(singing, guitar * 0.5, 44100)

    seen_Raw = []
    class Separator:
        def __init__(self, **kwargs): pass
        def separate(self, clip, pbar):
            is_first = len(seen_Raw) == 1
            voc = guitar * 0.005 if is_first else singing
            return {'Vocals': np.stack((voc, voc), axis=1), 'Instrumental': np.stack((guitar, guitar), axis=1)}
    class Converter:
        def __init__(self, config): pass
        def get_vc(self, name): pass
        def vc_single(self, *args):
            return 'ok', (48000, (singing[:48000] * 12000).astype('<i2'))

    def candidates(query, *, proxy='', max_candidates=2):
        for raw, key in [(b'inst_only', 'bili:BV0000000001'), (b'real_song', 'bili:BV0000000002')]:
            seen_Raw.append(key)
            yield raw, key

    monkeypatch.setattr(song_cover, 'iter_song_candidates', candidates)
    monkeypatch.setattr(song_cover, 'decode_and_select_chorus', lambda raw, *, clip_seconds: np.stack((guitar, guitar), axis=0))
    monkeypatch.setattr(song_cover, 'compute_harmonic_shifts', lambda samples, rate: (0, 0))
    monkeypatch.setattr(song_cover, 'mix_cover', lambda *args: wav(rate=48000))
    monkeypatch.setitem(sys.modules, 'torch', SimpleNamespace(cuda=SimpleNamespace(empty_cache=lambda: None)))
    real_import = builtins.__import__
    def modules(name, *args, **kwargs):
        if name == 'configs.config': return SimpleNamespace(Config=dict)
        if name == 'infer.vc.modules': return SimpleNamespace(VC=Converter)
        if name == 'pymss': return SimpleNamespace(MSSeparator=Separator)
        return real_import(name, *args, **kwargs)
    monkeypatch.setattr(builtins, '__import__', modules)
    asset = tmp_path / 'asset'
    asset.touch()
    cache_dir = tmp_path / 'cache'
    sing = voice_service.load_singing({'singing': dict(
        rvc_root=tmp_path, index_path=asset, model_name='roxy.pth',
        separator_model=asset, separator_config=asset, cache_dir=cache_dir,
    )})
    assert sing('晴天 周杰伦') == wav(rate=48000)
    assert seen_Raw == ['bili:BV0000000001', 'bili:BV0000000002']
    cache = song_cover.SongCache(cache_dir)
    assert cache.get_by_track('bili:BV0000000001') is None
    assert cache.get_by_track('bili:BV0000000002') == wav(rate=48000)


def test_song_query_client_timeout_validation_and_missing_result():
    def handle(request):
        assert request.url.path == '/sing' and json.loads(request.content) == {'query': '晴天 周杰伦'}
        assert request.extensions['timeout']['read'] >= 48
        return httpx.Response(404, json={'status': 'not_found'})
    async def run():
        client = voice_output.Client(voice_output.Settings(enabled=True, timeout=1), transport=httpx.MockTransport(handle))
        for invalid in (None, ' ', 'x' * 101):
            assert (await client.sing_query(invalid)).status == 'input'
        assert (await client.sing(' 晴天 周杰伦 ')).status == 'not_found'
    asyncio.run(run())


@pytest.mark.parametrize(('low', 'high', 'expected'), [
    (130, 150, (12, 0)),
    (235, 390, (6, 6)),
    (345, 420, (0, 0)),
    (445, 660, (0, 0)),
    (580, 580, (-5, -5)),
])
def test_harmonic_shift_keeps_stems_locked(low, high, expected):
    pytest.importorskip('librosa')
    import numpy as np
    rate = 16000
    time = np.arange(rate) / rate
    vocal = np.concatenate([np.sin(2*np.pi*freq*time) for freq in (low, low, high)])
    assert song_cover.compute_harmonic_shifts(vocal, rate) == expected
    bleed = np.concatenate([np.zeros(rate, dtype='float32'), 0.2 * np.sin(2 * np.pi * 330 * time).astype('float32')])
    gate = song_cover.vocal_gate_envelope(bleed, rate)
    assert float(np.mean(gate[:rate // 2])) < 0.01 and float(np.mean(gate[-rate // 2:])) > 0.95


def test_chorus_and_accompaniment_mix():
    pytest.importorskip('av')
    pytest.importorskip('librosa')
    import numpy as np
    import soundfile as sf
    rate = 8000
    tone = np.sin(np.arange(60 * rate) * 2*np.pi*440/rate).astype('float32') * .2
    right = -tone.copy()
    right[30*rate:40*rate] = tone[30*rate:40*rate]
    source = io.BytesIO()
    sf.write(source, np.stack((tone, right), axis=1), rate, format='WAV')
    clip = song_cover.decode_and_select_chorus(source.getvalue(), clip_seconds=10, target_sr=rate)
    assert clip.shape == (2, 10*rate) and clip.dtype == np.float32
    assert np.mean(clip[0]*clip[1]) > .01
    with pytest.raises(ValueError, match='voice:not_found'):
        song_cover.decode_and_select_chorus(wav(1), target_sr=rate)
    assert song_cover.decode_and_select_chorus(wav(12), target_sr=rate).shape == (2, 12*rate)
    backing = clip[1, :rate]
    data = song_cover.mix_cover(np.zeros(48000, dtype='<i2'), 48000, backing, rate, -2)
    assert voice_output.validate_wav(data).duration == 1
    with wave.open(io.BytesIO(data)) as output:
        pcm = np.frombuffer(output.readframes(48000), '<i2').astype(float) / 32768
        assert output.getframerate() == 48000 and .04 < abs(pcm).max() <= .8911
        spectrum = abs(np.fft.rfft(pcm))
        assert abs(spectrum.argmax() - 440 * 2**(-2/12)) < 3


def test_spontaneous_voice_cooldown_and_explicit_bypass(monkeypatch):
    from test_speak_command import configure
    bridge, _ = configure(monkeypatch)
    cooldown = {}
    monkeypatch.setattr(bridge, '_voice_last_spontaneous_at', cooldown)
    monkeypatch.setattr(bridge, 'SPEAK_QUEUE', SimpleNamespace(submit=lambda *args, **kwargs: 'queued'))
    offered = []
    async def complete(session, tools, **kwargs):
        offered.append(any(tool['function']['name'] == 'speak' for tool in tools))
        return turn('好呀。')
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    async def run():
        for text in ('早上好', '晚安', '发条语音说说', '晚安'):
            event = make_at_event(text=text)
            await bridge.generate_direct_agent_reply(text, GROUP, event, {}, text)
            if text == '早上好':
                assert json.loads(bridge.submit_speak_tool(event, {'text': '你好。'}, epoch=0))['status'] == 'queued'
            if text == '发条语音说说':
                before = cooldown[GROUP]
                bridge.submit_speak_tool(event, {'text': '晚安。'}, epoch=0)
                assert cooldown[GROUP] == before
                cooldown[GROUP] -= bridge.SPONTANEOUS_VOICE_COOLDOWN_SECONDS
        assert offered == [True, False, True, True]
    asyncio.run(run())
