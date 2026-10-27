import asyncio
import json
import time

import pytest

from qq_hermes_bridge import conversation_release as release, speech_consistency as sc
from qq_hermes_bridge.native_chat import Turn


def review(turns, **kwargs):
    seen = []
    sequence = iter(turns)
    async def complete(messages, phase, remaining, tokens):
        seen.append((phase, tokens))
        return next(sequence)
    result = asyncio.run(sc.review('草稿', understanding={}, intent={}, evidence=[],
        deadline=time.monotonic()+30, token_budget=5000, complete=complete,
        available=lambda: True, normalize=str.strip, **kwargs))
    return result, seen


def verdict(ok):
    return Turn(True, {'role': 'assistant', 'content': json.dumps({
        'consistent': ok, 'issues': [] if ok else ['无来源的确定性断言']})}, output_tokens=20)


@pytest.mark.parametrize('strict,status', [(False, 'unavailable'), (True, 'inconsistent_unavailable')])
def test_failed_repair_retains_known_problem_only_on_candidate(strict, status):
    result, seen = review([verdict(False), Turn(False, reason='timeout')], strict_final=strict)
    assert result.status == status and result.repairs == 1
    assert len(seen) == 2 and seen[1][1] < seen[0][1]


def test_failed_recheck_cannot_revive_repaired_but_unchecked_text():
    result, _ = review([verdict(False), Turn(True, {'role':'assistant','content':'修正稿'}, output_tokens=20),
                       Turn(False, reason='transport_error')], strict_final=True)
    assert result.text == '修正稿' and result.status == 'inconsistent_unavailable'


def test_first_check_unavailable_remains_distinct_and_overbudget_pass_not_accepted():
    result, _ = review([Turn(False, reason='timeout')], strict_final=True)
    assert result.status == 'unavailable'
    huge = verdict(True)
    from dataclasses import replace
    result, _ = review([replace(huge, output_tokens=6000)], strict_final=True)
    assert result.status == 'unavailable'


@pytest.mark.parametrize('required,status,checks,repairs,kind,text', [
    (True,'consistent',1,0,'substantive_reply','checked'),
    (False,'consistent',2,1,'substantive_reply','checked'),
    (True,'unavailable',1,0,'unchecked_reply','draft'),
    (False,'unavailable',1,0,'control_drop',''),
    (True,'inconsistent',2,1,'minimal_ack','嗯，我在。'),
    (True,'inconsistent_unavailable',1,1,'minimal_ack','嗯，我在。'),
    (False,'inconsistent_unavailable',1,1,'control_drop',''),
    (True,'source_changed',1,0,'source_changed',''),
    (True,'unexpected',1,0,'minimal_ack','嗯，我在。'),
])
def test_release_matrix_never_sends_known_bad_body(required,status,checks,repairs,kind,text):
    async def check(body):
        assert body=='draft'
        return sc.Result('checked',status,checks,repairs)
    result=asyncio.run(release.finalize(' draft ',normalize=str.strip,review=check,
        available=lambda:True,reply_required=required))
    assert (result.kind,result.text)==(kind,text)


def test_edit_and_normalize_precede_review_with_no_post_check_rewrite():
    order=[]
    async def edit(body):order.append('edit');return body+' edited'
    def normalize(body):order.append('normalize');return body.strip()
    async def check(body):
        order.append('check');assert body=='draft edited'
        return sc.Result('最终已检查正文','consistent',2,1)
    result=asyncio.run(release.finalize('draft',edit=edit,normalize=normalize,review=check,
        available=lambda:True,reply_required=True))
    assert order==['edit','normalize','check'] and result.text=='最终已检查正文'


def test_revocation_during_review_suppresses_real_at_fallback():
    active=True
    async def check(body):
        nonlocal active
        active=False
        return sc.Result('known bad','inconsistent',2,1)
    result=asyncio.run(release.finalize('draft',normalize=str.strip,review=check,
        available=lambda:active,reply_required=True))
    assert result.kind=='source_changed' and not result.text
