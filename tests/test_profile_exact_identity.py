from qq_hermes_bridge import profiles


TEXT = '''# Members
## 12345
- 昵称：三月、March
- 经历：认识 123，大家说月亮很圆
## 123
- 昵称：月、Moon
- 经历：本人资料
## 456
- 昵称：其他人
- 经历：朋友 Moon
'''


def test_account_lookup_never_uses_substrings_or_body_references():
    sections = profiles.people_sections_from_text(TEXT)
    assert profiles.profile_display_name_by_qq('123', sections) == '月'
    assert profiles.profile_display_name_by_qq('12', sections) == '12'
    value = profiles.extract_person_profile('123', '三月', people_text=TEXT)
    assert '本人资料' in value
    assert '认识 123' not in value


def test_fallback_uses_exact_declared_alias_only():
    value = profiles.extract_person_profile('999', '月', people_text=TEXT)
    assert '本人资料' in value and '认识 123' not in value
    assert profiles.extract_person_profile('999', '亮很圆', people_text=TEXT) == profiles.NO_PERSON_PROFILE


def test_mentioned_account_does_not_pull_profile_that_mentions_it():
    value = profiles.extract_profiles_for_query(
        {'message': [{'type': 'at', 'data': {'qq': '123'}}]}, '这个人呢',
        sections=profiles.people_sections_from_text(TEXT), self_id='999')
    assert '本人资料' in value and '认识 123' not in value


def test_alias_tokens_and_long_cjk_questions():
    sections = profiles.people_sections_from_text(TEXT)
    def find(text):
        return profiles.extract_profiles_for_query({'message': []}, text, sections=sections, self_id='999')
    assert '本人资料' not in find('三月是谁')
    assert '认识 123' in find('三月是谁')
    assert '本人资料' in find('月 是谁')
    assert '本人资料' in find('Moon是谁')
    assert '本人资料' not in find('Moonlight是谁')
    assert '本人资料' not in find('12345')
