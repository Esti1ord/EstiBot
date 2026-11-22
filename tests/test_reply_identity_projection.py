from dataclasses import replace

from qq_hermes_bridge import glm_chat_eval


def prepared(key='same_display_name'):
    suite = glm_chat_eval.load_suite()
    case = next(c for c in suite['cases'] if c['id'] == key)
    return glm_chat_eval.prepare(suite, case)


def test_current_message_keeps_author_beside_current_text():
    item = prepared()
    current = item.messages[-1]['content']
    assert '刚收到的消息' in current
    assert item.accounts.label('222') in current
    assert item.accounts.label('333') not in current
    assert '我买的哪个出问题了' in current


def test_unique_names_resolve_but_same_names_and_self_remain_ambiguous():
    targets = prepared().controller.targets
    assert targets.resolve_control({'addressee': '奶茶'}) is None
    assert targets.resolve_control({'addressee': '墨鱼'}).addressee_id == '444'
    assert targets.resolve_control({'addressee': 'Esti'}) is None
    assert targets.resolve_control({'addressee': '未注册昵称'}) is None
    for handle, uid, name, label in targets.people:
        if name == '奶茶':
            assert targets.resolve_control({'addressee': label}).addressee_id == uid
    changed = replace(targets, people=tuple((h, u, 'Esti' if u == '444' else n, label)
                                          for h, u, n, label in targets.people))
    assert changed.resolve_control({'addressee': 'Esti'}) is None


def test_same_target_named_twice_is_still_one_account():
    item = prepared('forwarded_to_bot')
    targets = item.controller.targets
    assert targets.resolve_control({'addressee': '团子'}).addressee_id == '222'
    assert targets.resolve_control({'mentions': ['团子', item.accounts.label('222')]}) is None
