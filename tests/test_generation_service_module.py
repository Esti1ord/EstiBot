from qq_hermes_bridge import generation_service, model_output
from qq_hermes_bridge.prompt_envelope import PromptMessage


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


def test_generation_request_carries_structured_roles_and_explicit_legacy_fallback():
    source = [PromptMessage(role="system", content="secret policy"), PromptMessage(role="user", content="secret task")]
    request = generation_service.GenerationRequest(
        messages=source,
        compatibility_prompt="single user fallback",
        purpose="direct_reply",
    )
    source.append(PromptMessage(role="user", content="late mutation"))

    assert tuple(message.role for message in request.messages) == ("system", "user")
    assert request.legacy_prompt() == "single user fallback"
    assert "secret policy" not in repr(request.messages[0])
    assert "single user fallback" not in repr(request)


def test_generation_request_rejects_empty_or_invalid_structured_content():
    import pytest

    with pytest.raises(ValueError):
        generation_service.GenerationRequest()
    with pytest.raises(TypeError):
        generation_service.GenerationRequest(messages=("bad",))
    with pytest.raises(ValueError, match="purpose") as caught:
        generation_service.GenerationRequest(prompt="safe", purpose="secret purpose text")
    assert "secret" not in str(caught.value)
    with pytest.raises(ValueError, match="profile"):
        generation_service.GenerationRequest(prompt="safe", profile="future")


def test_generation_request_builds_role_preserving_fallback_when_adapter_needs_one_message():
    request = generation_service.GenerationRequest(messages=(
        PromptMessage(role="system", content="policy"),
        PromptMessage(role="user", content="task"),
    ))

    assert request.legacy_prompt() == "## SYSTEM\npolicy\n\n## USER\ntask"


def test_structured_prompt_text_remains_string_compatible_without_repr_leakage():
    import copy
    import pickle

    prompt = generation_service.StructuredPromptText(
        "secret compatibility prompt",
        (PromptMessage(role="user", content="secret task"),),
    )

    assert str(prompt) == "secret compatibility prompt"
    assert prompt.messages[0].role == "user"
    assert "secret" not in repr(prompt)
    import pytest
    with pytest.raises(AttributeError, match="immutable"):
        prompt.messages = ()
    for copied in (copy.copy(prompt), copy.deepcopy(prompt), pickle.loads(pickle.dumps(prompt))):
        assert type(copied) is generation_service.StructuredPromptText
        assert str(copied) == str(prompt)
        assert copied.messages == prompt.messages
        assert copied is not prompt


def test_structured_prompt_carries_private_naturalness_context_safely():
    import copy
    import pickle

    private = "PRIVATE_RECENT_OUTPUT"
    context = model_output.NaturalnessContext(
        route="direct",
        mode="answer",
        detail="one_sentence",
        stance="direct",
        fact_mode="local_context",
        recent_bot_outputs=(private,),
    )
    prompt = generation_service.StructuredPromptText("same bytes", (), context)

    assert str(prompt) == "same bytes"
    assert prompt.naturalness_context == context
    assert private not in repr(prompt)
    for copied in (copy.copy(prompt), copy.deepcopy(prompt), pickle.loads(pickle.dumps(prompt))):
        assert str(copied) == "same bytes"
        assert copied.naturalness_context == context

    import pytest
    with pytest.raises(TypeError, match="naturalness context"):
        generation_service.StructuredPromptText("safe", (), {"route": "direct"})


def test_structured_generation_contract_rejects_hostile_or_untyped_message_containers():
    import pytest

    class HostileIterable:
        def __iter__(self):
            raise AssertionError("secret iterator content")

    with pytest.raises(TypeError, match="tuple or list") as caught:
        generation_service.GenerationRequest(prompt="safe", messages=HostileIterable())
    assert "secret" not in str(caught.value)
    with pytest.raises(TypeError):
        generation_service.StructuredPromptText("safe", ("forged",))
