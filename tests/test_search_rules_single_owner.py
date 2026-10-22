import pytest
from qq_hermes_bridge import prompt_service, persona_prompt
from test_prompt_service_module import DIRECT_PROMPT_KWARGS


@pytest.mark.parametrize('compiler', ['build_rendered_chat_prompt', 'build_rendered_chat_envelope', 'build_rendered_chat_social_v2'])
@pytest.mark.parametrize('custom', [False, True])
def test_search_evidence_rules_have_one_copy(compiler, custom):
    options = dict(DIRECT_PROMPT_KWARGS)
    if custom:
        options['persona'] = persona_prompt.GROUP_ROLE_HEADER + '\n虚构群角色'
    result = getattr(prompt_service, compiler)(**options)
    text = result.text if hasattr(result, 'text') else result.compatibility_text
    expected = 0 if compiler == 'build_rendered_chat_social_v2' else 1
    for rule in prompt_service.DIRECT_SEARCH_EVIDENCE_RULES:
        assert text.count(rule) == expected
    if expected == 0:
        assert '不编造' in text
