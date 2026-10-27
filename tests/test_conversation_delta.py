from qq_hermes_bridge.conversation_expression import DirectExpressionController
from test_conversation_expression import targets
from test_conversation_controller import run, submit, SKIP
from test_conversation_social_plan import proposal
from test_answer_agent import turn


def test_final_arrival_cancels_old_draft_and_replans_with_original_budget():
    state=DirectExpressionController(targets(), final_recheck=True)
    calls=[]
    def arrivals(limit):calls.append(limit);return '同一作者更正：目的地换成北码头。'
    updated=proposal(ref='p1')
    updated['turn_plan']['point']='按新的目的地说明。'
    updated['turn_plan']['focus_refs']=['final_delta']
    result,seen,_,_=run([submit(proposal()),turn('旧正文'),submit(updated),turn('新正文')],
        state=state,arrivals=arrivals,max_rounds=4)
    assert result.text=='新正文' and result.delivery.addressee_id=='222'
    assert state.delta_redecisions==1 and len(calls)==1 and len(seen)==4
    assert seen[-1][4] < seen[0][4]
    assert state.action=='answer' and 'final_delta' in state.observations


def test_optional_candidate_can_stop_after_delta():
    state=DirectExpressionController(targets(),final_recheck=True)
    result,_,_,_=run([submit(proposal()),turn('旧正文'),SKIP],state=state,
        arrivals=lambda _: '原作者表示不需要继续了。')
    assert not result.text and result.delivery.action=='silence'
    assert state.plan is state.action is state.addressee is None


def test_no_new_arrival_does_not_spend_a_model_round_and_default_does_not_collect():
    for enabled in (False,True):
        calls=[]
        def arrivals(limit):calls.append(limit);return ''
        state=DirectExpressionController(targets(),final_recheck=enabled)
        result,seen,_,_=run([submit(proposal()),turn('原正文')],state=state,arrivals=arrivals)
        assert result.text=='原正文' and len(seen)==2 and len(calls)==int(enabled)


def test_no_extra_round_and_no_stale_body_when_delta_cannot_fit():
    state=DirectExpressionController(targets(),final_recheck=True)
    result,seen,_,_=run([submit(proposal()),turn('旧正文')],state=state,
        arrivals=lambda _: '新条件',max_rounds=3)
    assert not result.text and result.reason=='controller_delta_budget'
    assert len(seen)==2 and state.plan is state.action is state.addressee is None


def test_revocation_during_final_read_cannot_send_even_with_real_at():
    active=True
    def arrivals(limit):
        nonlocal active
        active=False
        return 'new'
    state=DirectExpressionController(targets(True),final_recheck=True,available=lambda:active)
    result,_,_,_=run([submit(proposal()),turn('旧正文')],state=state,required=True,arrivals=arrivals)
    assert not result.text and result.reason=='controller_source_changed'


def test_failed_final_read_is_not_treated_as_empty_success():
    def broken(limit):raise OSError('private detail')
    state=DirectExpressionController(targets(),final_recheck=True)
    result,_,_,_=run([submit(proposal()),turn('旧正文')],state=state,arrivals=broken)
    assert not result.text and result.reason=='controller_delta_unavailable'


def test_actual_arrival_reader_reports_budget_omission_for_final_check():
    from qq_hermes_bridge.chat_arrivals import Reader, OMITTED
    from qq_hermes_bridge.speaker_identity import GroupAccounts
    reader=Reader(101,GroupAccounts(101,'999'),[])
    rows=[{'group_id':101,'user_id':222,'message_id':'1','name':'虚构甲','text':'新条件'}]
    assert reader.collect(rows,1,report_omitted=True)==OMITTED.strip()
    # Explicitly mark unavailable coverage instead of falsely claiming quiet.
    legacy=Reader(101,GroupAccounts(101,'999'),[])
    assert legacy.collect(rows,1)==''
