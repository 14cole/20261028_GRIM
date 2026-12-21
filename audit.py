"""Reduce already audited trials. No timings from dense-reference runs enter the paired benchmark."""
from pathlib import Path
import json,csv
import numpy as np
from shapes import CASES
import trial
from circle import series
def table(name,rows):
    with Path('results',name+'.csv').open('w',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def audit():
    data=[]
    curve=[]
    for key in (Path('plan').read_text()+Path('extras').read_text()).split():
        folder=Path('work/check')/key
        weighted=(folder/'checkw.json').exists()
        def read(tag):
            return json.loads((folder/(tag+'.json')).read_bytes())
        ref=read('referencebase')
        truth=np.load(folder/'referencebase.npy',allow_pickle=False)
        assert trial.sha(truth)==ref['fields']
        if weighted:
            ref=read('checkw')
            assert trial.sha(truth)==ref['fields']
        order=['autobase','autoradial','stock0','compressedradial']
        if weighted:order+=['wbase','wradial']
        assert len(ref['batches'])==4
        if key.startswith('cyl'):
            analytic=series(22)
            assert max(abs(analytic-series(28)))<1.e-13
            for t in ['referencebase']+order:
                fields=np.load(folder/(t+'.npy'),allow_pickle=False)
                ratio=fields/analytic
                curve.append(dict(key=key,method=t,vv=float(abs(ratio[:,0]-1).max()),hh=float(abs(ratio[:,1]-1).max()),
                              db=float(abs(20*np.log10(abs(ratio))).max()),degrees=float(abs(np.angle(ratio,deg=True)).max())))
        case='panel' if key in CASES else 'control' if key.startswith(('fresh','cyl')) else 'stress'
        for tag,baseline in zip(order,[t for s in order[::2] for t in (s,s)]):
            record=read(tag)
            assert record['mesh']==ref['mesh'] and record['scene']==ref['scene'] and record['quality']
            pol=np.array([block['audit'][tag] for block in ref['batches']])
            assert sum(b['shape'][1] for b in ref['batches'])==722
            actual,old=[np.load(folder/(s+'.npy'),allow_pickle=False) for s in (tag,baseline)]
            stats=trial.compare(actual,truth)
            assert stats==ref['comparisons'][tag]
            misses=[abs(x-truth)>1.e-10*abs(truth).max(axis=0) for x in (old,actual)]
            delta=trial.compare(actual,old)
            parts=record['parts']
            data.append(dict(key=key,group=case,method=tag,backend=record['backend'],size=record['n'],cond=record['condition'],
                physical=pol[:,0].max(),equilibrated=pol[:,1].max(),p_miss=int(pol[:,2].sum()),eq_miss=int(pol[:,3].sum()),
                **stats,vs_original=delta['peak'],added_field=int((misses[1]&~misses[0]).sum()),cleared_field=int((misses[0]&~misses[1]).sum()),
                eligible=record.get('pair_count',{}).get('eligible',0) if tag in ('autoradial','compressedradial') else '',
                excluded=record.get('pair_count',{}).get('unchanged',0) if tag in ('autoradial','compressedradial') else '',
                rank=max([p['max_rank'] for p in parts],default=0),store=sum(p['retained_bytes'] for p in parts),
                coeff=sum(p['geometry_coefficients'] for p in parts)//max([p['shared_query_targets'] or 1 for p in parts],default=1),
                sampled=max([p['sampled_row_error'] for p in parts],default=0.),rhs=record['rhs'],field_sha=record['fields'],
                mesh=record['mesh'],reference_sha=ref['fields']))
    table('audit',data)
    table('series',curve)
    for method in order+['wbase','wradial']:
        group=[r for r in data if r['method']==method]
        if not group:continue
        print(method,len(group),'misses',*[sum(r[k] for r in group) for k in ('p_miss','eq_miss','misses','added_field','cleared_field')])
        print('  max',*['%.3g'%max(r[k] for r in group) for k in ('physical','equilibrated','peak','phase','db','vs_original')])
if __name__=='__main__':audit()
