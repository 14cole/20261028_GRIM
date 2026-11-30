"""Rebuild qualification and accuracy from the per-angle fields of both codes."""
import json
from common import *

def error(a,b):return float(max(abs(a-b))/max(abs(b)))

def read(p):
    with np.load(p,allow_pickle=False) as f:
        assert np.array_equal(f['angles'],ANGLES)
        return {k:f[k] for k in ('TE','TM')}

def compute():
    refs={};ir={}
    for c in FREQ:
        paths=sorted((HERE/'references').glob(c+'-*.npz')); ds={p.stem:read(p) for p in paths}
        if len(ds)<4:continue
        best=max((p for p in paths if '-nys-' in p.name),key=lambda p:(int(p.stem.split('-p')[-1]),int(p.stem.split('-m')[-1].split('-')[0])))
        truth=ds[best.stem];ir[c]=truth
        def bound(k):
            return max(max(abs(a[k]-b[k]))/max(abs(truth[k])) for a in ds.values() for b in ds.values())
        refs[c]=dict(primary=best.stem,differences={s:{k:error(v[k],truth[k]) for k in truth} for s,v in ds.items()},uncertainty={k:float(bound(k)) for k in truth})
    rows=[]
    for fp in sorted((HERE/'runs').glob('*.json')):
        r=json.loads(fp.read_text());c=r['case']; md=r.get('metadata') or {};am=md.get('adaptive_mesh') or {}; lim=r['target'];row={k:r[k] for k in ('case','frequency_ghz','target','n','baseline','margin','process_wall_s','peak_mib','status')};row.update(run=fp.stem,route=am.get('strategy'),panels=md.get('panel_count'),degree=md.get('polynomial_degree'),condition=md.get('condition_est_max'),change=(md.get('mesh_convergence') or {}).get('complex_max_normalized'),refusal=r.get('reason'))
        if row['status']=='published' and c in ir:
            field=read(fp.with_suffix('.npz'));row['error']={k:error(field[k],ir[c][k]) for k in field};row['uncertainty']=refs[c]['uncertainty'];row['classification']='reference outside budget' if max(row['uncertainty'].values())>.2*lim else 'wrong' if max(row['error'][k]-row['uncertainty'][k] for k in field)>lim else 'inside' if max(row['error'][k]+row['uncertainty'][k] for k in field)<=lim else 'overlapping';
        if row['route'] is None and '_submitted_order_pair' in r.get('trace',''): row['route']='submitted_p2_p3'
        row['graded']=r.get('graded',0)
        rows.append(row)
    return dict(references=refs,rows=rows)
if __name__=='__main__': print(json.dumps(compute(),indent=1))
