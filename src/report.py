import hashlib,json,csv,os
from pathlib import Path
import numpy as np
from score import scores,physics

def read(p):
    return json.loads(p.read_text())
def load(p):
    with np.load(p.with_suffix('.npz'),allow_pickle=False) as z:
        a=z['fields']
        assert hashlib.sha256(a.tobytes()).hexdigest()==read(p)['digest']
        return a,z['inc'],z['obs']
def save(name,rows):
    with open(name,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def fits(folder="raw"):
    for lu in sorted(Path(folder).glob('*-lu.json')):
        d=read(lu);tag=lu.stem[:-3]
        ref,i,o=load(lu)
        refp=physics(ref,i,o)
        for s in sorted(lu.parent.glob(tag+'-*.json')):
            if s==lu:continue
            r=read(s);a,ii,oo=load(s)
            assert np.array_equal(i,ii) and np.array_equal(o,oo) and r['backend']=='cpu_hmatrix'
            checks=[z for z in d['checks'] if z['mode']==r['mode']]
            assert [q['index'] for q in checks]==[0,1]
            t=np.concatenate([z['total'] for z in checks],axis=1)
            ph,eq=t.max(axis=1)
            stats=physics(a,i,o)
            count=sum(x['interaction_lists']+x['dense_interaction_lists'] for x in r['ops'])
            chosen=count if r['mode']=='half' else sum(1 for x in r['events'] if x[5] not in (1.,[1.,1.]))
            yield dict(case=tag,mode=r['mode'],dim=r['unknowns'],gate=r['gate'],cond=r['cond'],
                   queries=r['requests'],rank=max(x['max_rank'] for x in r['ops']),inverse=r['irank'],
                   retained=sum(x['retained_bytes'] for x in r['ops'])/2**20,
                   lists=count,selected=chosen,dense_lists=sum(x['dense_interaction_lists'] for x in r['ops']),
                   columns=t.shape[1],ph=ph,eq=eq,miss=int((t.max(axis=0)>1.e-12).sum()),
                   retained_eq=max(max(z['retained'][1]) for z in checks),operator_eq=max(max(z['operator'][1]) for z in checks),
                   **scores(a,ref),**stats,
                   energy_change=max(abs(stats[k]-refp[k]) for k in ('energy_low','energy_high')))
if __name__=='__main__':
    data=list(fits())+list(fits("refine"))
    save('fits.csv',data)
    for r in data:
        print('{case} {mode:8} {queries:9} {rank:3} {retained:5.1f} eq{eq:7.1e} field{field:7.1e} floor{floor:7.1e} misses {miss}/{field_miss}/{floor_miss}/{phase_miss}'.format(**r))
