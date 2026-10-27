"""Retired handwritten data cannot affect live prompts, identity or deletion."""
from pathlib import Path

import pytest

from test_profiles import load_bridge_module, make_event


@pytest.mark.parametrize('renderer', ['legacy', 'envelope', 'social_v2', 'transcript_v1'])
@pytest.mark.parametrize('group', [975688631, 24681012])
def test_all_live_renderers_ignore_old_files_and_keep_automatic_memory(monkeypatch, tmp_path, renderer, group):
    old = tmp_path / 'legacy-people.md'
    group_dir = tmp_path / 'groups'
    directory = group_dir / str(group)
    directory.mkdir(parents=True)
    poison = '# People\n## 123456789\n- 昵称：小明、过时称呼\n- 标签：武汉\n- 备注：LEGACY_PROFILE_POISON\n'
    old.write_text(poison)
    local = directory / 'people.md'
    local.write_text(poison)
    monkeypatch.setenv('PEOPLE_FILE', str(old))
    monkeypatch.setenv('GROUP_CONFIG_DIR', str(group_dir))
    bridge = load_bridge_module()
    assert not hasattr(bridge, 'PEOPLE_FILE')
    monkeypatch.setattr(bridge, 'PROMPT_RENDERER', renderer)
    monkeypatch.setattr(bridge, 'DIRECT_PROMPT_PROFILE', 'rich')
    monkeypatch.setattr(bridge, 'normal_chat_persona_bundle_for_prompt', lambda gid: '保留的管理员角色')
    monkeypatch.setattr(bridge, 'background_fact_context_for_prompt', lambda *a, **kw: 'AI_MEMORY_CURRENT')
    monkeypatch.setattr(bridge, 'episodic_context_for_prompt', lambda *a, **kw: '')
    read = Path.read_text
    def guard(path, *args, **kwargs):
        if path in {old, local}:
            pytest.fail('retired profiles must not even be read')
        return read(path, *args, **kwargs)
    monkeypatch.setattr(Path, 'read_text', guard)
    event = make_event(text='小明在武汉怎么样')
    event['group_id'] = group
    prompt = bridge.build_prompt(event, '小明在武汉怎么样')
    assert '保留的管理员角色' in prompt and 'AI_MEMORY_CURRENT' in prompt
    assert 'LEGACY_PROFILE_POISON' not in prompt and '过时称呼' not in prompt
    assert all(title not in prompt for title in ('提问者资料', '被提及成员背景', '相关群友资料'))
    # Removing the automatic result must not resurrect the handwritten source.
    monkeypatch.setattr(bridge, 'background_fact_context_for_prompt', lambda *a, **kw: '')
    after = bridge.build_prompt(event, '小明在武汉怎么样')
    assert 'AI_MEMORY_CURRENT' not in after and 'LEGACY_PROFILE_POISON' not in after
    assert read(old) == poison and read(local) == poison


def test_display_names_use_only_platform_event_and_same_group_history(monkeypatch):
    bridge = load_bridge_module()
    group = 975688631
    rows = {group: [{'user_id': 22, 'name': '平台现名'}], group + 1: [{'user_id': 23, 'name': '别群名字'}]}
    monkeypatch.setattr(bridge, 'recent_messages_for_group', lambda gid: rows.get(gid, []))
    event = make_event()
    event['message'] = [{'type': 'at', 'data': {'qq': '22'}},
                        {'type': 'at', 'data': {'qq': '23'}},
                        {'type': 'at', 'data': {'qq': '24', 'name': '平台提供名'}}]
    accounts = bridge.account_roster_for_event(event)
    assert accounts.names['22'] == '平台现名'
    assert '23' not in accounts.names
    assert accounts.names['24'] == '平台提供名'
    labels = ' '.join(bridge.mentioned_people_labels(event))
    assert '平台现名' in labels and '平台提供名' in labels
    assert '别群名字' not in labels and '未获取显示名' in labels
    assert bridge.message_to_text('[CQ:at,qq=23]') == '@23'


def test_live_admin_overview_does_not_advertise_removed_profile_sections():
    from qq_hermes_bridge import admin_view
    request = admin_view._request_for_kind('direct', group_id=101, max_prompt_chars=1000)
    assert not any(section.source == 'group_profile' for section in request.sections)
