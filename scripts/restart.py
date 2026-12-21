"""Exercise checkpointed API separately from the desktop fresh-run path."""
import tempfile,sys,json
from pathlib import Path
src=Path(__file__).with_name('stream_cases.py').read_text().split('\nout={}')[0]
exec(compile(src,'instrumentation','exec'))
data={}
with tempfile.TemporaryDirectory() as home:
    for trial in ['cold','failed','resume','hot']:
        ns['sent']=[]
        root=Path(home)/('cold' if trial=='cold' else 'restart')
        row=ns['probe'](True,fr=(1.,1.1),where=1,channel=1,cause='memory' if trial=='failed' else 'none',
                        trigger=1,store=root)
        row['delivered']=len(row['delivered'])
        data[trial]=row
        print(trial,row.get('discard'),row.get('error_class'),row['seen'],row['saved'],flush=True)
        Path(sys.argv[2]).write_text(json.dumps(data,indent=1,allow_nan=False)+'\n')
assert data['failed']['saved']==[1.] and data['failed']['discard']==1.1
assert data['resume']['seen']==[1] and data['hot']['seen']==[]
for key in ('fields','order','checkpoint'):
    assert data['cold'][key]==data['resume'][key]==data['hot'][key]
