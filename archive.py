"""Assemble small performance and error records from local checks. Never include solution arrays."""
from pathlib import Path
import csv,json
def read(p):
    return json.loads(p.read_bytes())
def small():
    full={}
    for key in (Path('plan').read_text()+Path('extras').read_text()).split():
        loc=Path('work/check')/key
        weighted=key.startswith(('contrast','cyl'))
        ref=read(loc/('checkw.json' if weighted else 'referencebase.json'))
        assert ref['fields']==read(loc/'referencebase.json')['fields']
        full[key]={t:ref[t] for t in ('batches','mesh','scene','fields','comparisons','quality','n')}
    Path('results/batches.json').write_text(json.dumps(full,separators=(',',':'))+'\n')
    tests={}
    for arm in ('base','radial'):
        text=Path('tests-'+arm+'.log').read_text()
        assert 'Ran 188 tests' in text and '\nOK\n' in text and 'skipped' not in text
        tests[arm]=text.splitlines()[-3 if arm=='base' else -4:]
    Path('results/suites.json').write_text(json.dumps(tests,indent=2)+'\n')
def large():
    import numpy as np
    import trial
    rows=[]
    for key in ['largemagnet','largebacked','largeloose']:
        loc=Path('work/check')/key
        ref=read(loc/'ref.json')
        old,new,y=[np.load(loc/(name+'.npy'),allow_pickle=False) for name in ('base','radial','ref')]
        diff=trial.compare(new,old)
        misses=[abs(x-y)>1.e-10*abs(y).max(axis=0) for x in (old,new)]
        for tag in ('base','radial'):
            a=read(loc/(tag+'.json'))
            assert ref['quality'] and a['quality'] and a['mesh']==ref['mesh'] and a['scene']==ref['scene']
            assert sum(b['shape'][1] for b in a['batches'])==722
            err=[b['audit'][tag] for b in ref['batches']]
            parts=a['parts']
            rows.append(dict(key=key,method=tag,backend=a['backend'],size=a['n'],condition=a['condition'],solver=a['seconds'],
                 assembly=a['stages']['hmatrix_assembly'],factor=a['stages']['factorization'],peak_MiB=a['peak'],
                 coefficient=sum(p['geometry_coefficients'] for p in parts)//max(p['shared_query_targets'] or 1 for p in parts),
                 rank=max(p['max_rank'] for p in parts),store=sum(p['retained_bytes'] for p in parts),physical=max(x[0] for x in err),
                 equilibrated=max(x[1] for x in err),p_miss=sum(x[2] for x in err),eq_miss=sum(x[3] for x in err),
                 **ref['comparisons'][tag],eligible=a['pair_count'].get('eligible',''),vs_original=diff['peak'] if tag=='radial' else 0.,
                 added=int((misses[1]&~misses[0]).sum()) if tag=='radial' else 0,
                 cleared=int((misses[0]&~misses[1]).sum()) if tag=='radial' else 0,
                 mesh=a['mesh'],field_sha=a['fields'],reference_sha=ref['fields']))
    with open('results/scale.csv','w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        out.writeheader()
        out.writerows(rows)
if __name__=='__main__':
    small()
    large()
