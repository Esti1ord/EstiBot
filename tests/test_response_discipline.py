"""Fixed-policy checks with invented local text; no effect evaluator."""
import pytest

from qq_hermes_bridge import prompt_service, response_discipline


def test_policy_only_accepts_exact_flags_and_revalidates_forged_values():
    with pytest.raises(ValueError, match="discipline:"):
        response_discipline.ResponseDiscipline(evidence="yes")
    policy = response_discipline.ResponseDiscipline(evidence=True)
    object.__setattr__(policy, "evidence", "injected instruction")
    with pytest.raises(ValueError, match="discipline:"):
        response_discipline.rules(policy)


@pytest.mark.parametrize("evidence,realization", [(False, False), (True, False), (False, True), (True, True)])
def test_evidence_and_realization_switches_are_independent(evidence, realization):
    rules = response_discipline.rules(response_discipline.ResponseDiscipline(evidence=evidence, realization=realization))
    assert (response_discipline.EVIDENCE_RULE in rules) is evidence
    assert (response_discipline.REALIZATION_RULE in rules) is realization


@pytest.mark.parametrize("route", ["direct", "proactive"])
@pytest.mark.parametrize("renderer", ["legacy", "envelope", "social_v2"])
def test_evidence_rule_is_shared_trusted_and_absent_when_disabled(route, renderer):
    kwargs = dict(group_id=101, date_context="", context_summaries="", recent_context="成员声称某结论", persona="")
    if route == "direct":
        kwargs.update(reply_context="", reply_to_bot_note="", nick="成员", user_id=2,
                      mentioned_labels="", user_text="这个说法对吗？", person_profile="", mentioned_profiles="",
                      related_profiles="", max_prompt_chars=3500, style_hint="简短")
        factory = prompt_service.build_direct_prompt_request
    else:
        kwargs.update(reasons=[])
        factory = prompt_service.build_proactive_prompt_request
    render = {
        "legacy": lambda r: prompt_service.render_prompt(r).text,
        "envelope": lambda r: prompt_service.render_prompt_envelope(prompt_service.build_prompt_envelope(r)).compatibility_text,
        "social_v2": lambda r: prompt_service.build_rendered_social_prompt(r).compatibility_text,
    }[renderer]
    control = render(factory(**kwargs))
    assert render(factory(**kwargs, response_discipline_context=None)) == control
    value = response_discipline.ResponseDiscipline(evidence=True)
    request = factory(**kwargs, response_discipline_context=value)
    result = render(request)
    assert result.count(response_discipline.EVIDENCE_RULE) == 1
    assert "成员声称某结论" in result
    assert result.count("<SILENT>") == (route == "proactive")
    if renderer == "social_v2":
        envelope = prompt_service.build_social_prompt_envelope(request)
        assert next(p for p in envelope.parts if p.key == "response_discipline").trust == "trusted"
