"""Invented feedback metadata only; observations never imply human approval."""
import json

import pytest

from qq_hermes_bridge import onebot, speech_feedback as sf


GROUP_A, GROUP_B = 'a' * 16, 'b' * 16


def notice(**changes):
    return {'post_type': 'notice', 'notice_type': 'group_msg_emoji_like',
            'group_id': 101, 'message_id': 19, 'user_id': 22,
            'likes': [{'emoji_id': '128077', 'count': 2}], **changes}


def test_napcat_notice_parser_has_exact_bounded_shape():
    assert onebot.reaction_counts(notice()) == (('128077', 2),)
    assert onebot.reaction_counts(notice(likes=[{'emoji_id': 76, 'count': 0}])) == (('76', 0),)


@pytest.mark.parametrize('patch', [
    {'post_type': 'message'}, {'notice_type': 'unknown'}, {'likes': 'text'},
    {'likes': []}, {'likes': [{'emoji_id': 'private words', 'count': 1}]},
    {'likes': [{'emoji_id': '76', 'count': True}]},
    {'likes': [{'emoji_id': '76', 'count': -1}]},
    {'likes': [{'emoji_id': '76', 'count': 1000001}]},
    {'likes': [{'emoji_id': '76', 'count': 1}] * 33},
])
def test_reaction_parser_rejects_unsupported_or_malformed_input(patch):
    assert onebot.reaction_counts(notice(**patch)) == ()


def test_counts_are_snapshots_not_additive_votes_and_groups_are_separate():
    probe = sf.Probe()
    probe.sent(GROUP_A, 'reply-key', now=100., stance='banter', spontaneous=True)
    assert not probe.reaction(GROUP_B, 'reply-key', (('76', 5),), now=101.)
    assert probe.reaction(GROUP_A, 'reply-key', (('76', 5), ('99', 2)), now=101.)
    probe.reaction(GROUP_A, 'reply-key', (('76', 5),), now=102.)
    probe.reaction(GROUP_A, 'reply-key', (('76', 0),), now=103.)
    report = probe.review(GROUP_A, now=104.)
    assert report['reaction_counts'] == {'like': 0, 'other': 2}
    assert probe.review(GROUP_B, now=104.)['samples'] == []
    assert 'reply-key' not in json.dumps(report)


@pytest.mark.parametrize('text,kind', [('说得对！', 'positive'), ('答非所问', 'negative'),
                                      ('没懂？', 'unclear'), ('他说得对吗', ''), ('x' * 100, '')])
def test_short_feedback_is_exact_and_bounded(text, kind):
    assert sf.short_feedback(text) == kind


def test_short_feedback_requires_reply_or_immediate_next_message_and_expires():
    probe = sf.Probe()
    probe.sent(GROUP_A, 'first', now=100., stance='answer', spontaneous=True)
    assert probe.inbound(GROUP_A, '另一个话题', now=101.) == ''
    assert probe.inbound(GROUP_A, '说得对', now=102.) == ''
    assert probe.inbound(GROUP_A, '说得对', reply_key='first', now=103.) == 'positive'
    assert probe.inbound(GROUP_B, '答非所问', reply_key='first', now=104.) == ''
    assert probe.inbound(GROUP_A, '说得对', reply_key='first', now=401.) == ''
    assert probe.review(GROUP_A, now=402.)['samples'][0]['feedback_counts'] == {'positive': 1}


def test_unquoted_immediate_feedback_counts_once_and_new_reply_replaces_association():
    probe = sf.Probe()
    probe.sent(GROUP_A, 'first', now=100., stance='answer', spontaneous=True)
    probe.sent(GROUP_A, 'second', now=101., stance='banter', spontaneous=True)
    assert probe.inbound(GROUP_A, '没懂', now=102.) == 'unclear'
    assert probe.inbound(GROUP_A, '没懂', now=103.) == ''
    rows = probe.review(GROUP_A, now=104.)['samples']
    assert rows[0]['feedback_counts'] == {'unclear': 1} and rows[1]['feedback_counts'] == {}


def test_bounded_retention_clear_and_review_output_are_content_free():
    probe = sf.Probe()
    for i in range(sf.MAX_RECORDS + 5):
        probe.sent(GROUP_A, str(i), now=float(i), stance='answer', spontaneous=i % 2 == 0)
    report = probe.review(GROUP_A, now=210., limit=10000)
    assert report['tracked_replies'] == sf.MAX_RECORDS
    assert all(set(row) == {'group_hash', 'timestamp', 'stance', 'feedback_counts', 'reaction_counts'}
               for row in report['samples'])
    assert all(row['stance'] == 'answer' for row in report['samples'])
    probe.sent(GROUP_B, 'unrelated', now=211., stance='private text', spontaneous=True)
    probe.clear(GROUP_A)
    assert not probe.review(GROUP_A, now=212.)['samples']
    assert probe.review(GROUP_B, now=212.)['stance_counts'] == {'unknown': 1}
    assert not probe.review(GROUP_B, now=sf.RETENTION_SECONDS + 212.)['samples']
