import importlib.util
from pathlib import Path


def test_threshold_comparison_is_monotonic_and_content_free():
    path=Path(__file__).resolve().parents[1]/'scripts/report-atmosphere-observer.py'
    spec=importlib.util.spec_from_file_location('observer_report',path)
    report=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(report)
    records=[]
    for urge in (0,60,80,90):
        records.append({'stage':'atmosphere_observation','data':{
            'status':'observed','duration_ms':2000,'candidate':urge>=70,
            'new_messages_during_call':1,
            'observation':{'urge':urge,'point':'private point' if urge else '',
                           'anchor':'message:1' if urge else '', 'note':'private note'}}})
    records.extend([{'stage':'received'}, {'stage':'atmosphere_observation','data':{'status':'failed'}}])
    result=report.summarize(records,[50,70,85])
    assert result['candidates_by_threshold']=={'50':3,'70':2,'85':1}
    assert result['counts']['failed']==1 and result['median_seconds']==2
    assert 'private' not in str(result) and 'message:1' not in str(result)
