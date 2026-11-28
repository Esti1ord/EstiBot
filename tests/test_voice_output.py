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

from qq_hermes_bridge import answer_agent, chat_archive, outbound, reply_trace, voice_output, voice_service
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
