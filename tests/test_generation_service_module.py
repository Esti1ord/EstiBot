from qq_hermes_bridge import generation_service


def test_text_generation_service_passes_provider_neutral_request_to_adapter():
    requests = []

    def adapter(request):
        requests.append(request)
        return {"ok": True, "text": "reply", "reason": "", "phase": "primary"}

    service = generation_service.TextGenerationService(adapter)
    request = generation_service.GenerationRequest(
        prompt="prompt",
        group_id=1079839771,
        purpose="direct_reply",
        use_context=False,
        profile="direct_strong",
    )

    result = service.generate(request)

    assert requests == [request]
    assert result == generation_service.GenerationResult(
        ok=True,
        text="reply",
        reason="",
        metadata={"phase": "primary"},
    )
    assert result.to_mapping() == {"ok": True, "text": "reply", "reason": "", "phase": "primary"}


def test_generation_result_does_not_treat_empty_text_as_success():
    result = generation_service.GenerationResult.from_mapping({"ok": True, "text": "", "reason": "empty_output"})

    assert result.ok is False
    assert result.text == ""
    assert result.reason == "empty_output"
