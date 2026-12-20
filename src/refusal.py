"""Fault injection outside the timing series. One refusal before a real worker's solve."""
import os, sys, json, tempfile, subprocess
from pathlib import Path
import numpy as np
src=Path(__file__).resolve().parent
base=Path.cwd()/'raw'
rows=[]
for case,freq in [('even',1.2),('foil',.95)]:
    rec=json.loads((base/f'{case}-main1.json').read_text())
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)/'raw'
        tmp.mkdir()
        cmd=[sys.executable,'-B',str(src/'run.py'),rec['name'],'probe',','.join(map(str,rec['f'])),
             str(rec['budget']),'auto','4','fail='+str(freq)]
        if case=='even':cmd.append('size=85')
        subprocess.run(cmd,cwd=td,check=True)
        out=json.loads((tmp/'probe.json').read_text())
        values=np.load(tmp/'probe.npy')
    execution=out['exec']
    one=[r['f'] for r in out['jobs'] if not r.get('ok')]
    assert one==[freq] and out['gates'] and len(out['finished'])==len(rec['f'])
    assert sorted(r['f'] for r in out['finished'])==sorted(rec['f'])
    assert len(out['jobs'])==len(rec['f'])
    assert execution['units_deferred_for_memory']==1
    ref=np.load(base/f'{case}-fund1.npy')
    err=np.max(abs(values-ref)/np.max(abs(ref),axis=1,keepdims=True),axis=(1,2))
    assert max(err)<1e-10
    rows.append(dict(case=case,freq=freq,order=rec['f'],vs_fund=err.tolist(),refusals=one,
                     completed=len(out['finished']),sample_count=values.size,gates=out['gates']))
Path('tables/refusal.json').write_text(json.dumps(rows,allow_nan=False)+'\n')
