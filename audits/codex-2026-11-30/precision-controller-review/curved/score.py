"""Cross-code checks and per-channel decision margins on literally identical polygons."""
import json
import numpy as np
from common import *

def ref_paths(s):
    if s=='smooth':return {'oracle':'oracle-smooth-6-1-36-m1','oracle_prev':'oracle-smooth-6-0-32-m1','galerkin':'reference-smooth-n4-t0-g1-m1','galerkin_prev':'reference-smooth-n2-t0-g1-m1'}
    return {'oracle':f'oracle-{s}-7-2-42-m1','oracle_prev':f'oracle-{s}-7-1-38-m1','galerkin':f'reference-{s}-n12-t0-g1-m1','galerkin_prev':f'reference-{s}-n8-t0-g1-m1'}

def load_fields(path):
    with np.load(path,allow_pickle=False) as z:
        assert np.array_equal(z['angles'],ANG)
        return {p:z[p].copy() for p in ('TE','TM')}

def references(s):
    F={k:load_fields(ROOT/'references'/(stem+'.npz')) for k,stem in ref_paths(s).items()};delta={};details={}
    for pol in ('TE','TM'):
        o=F['oracle'][pol];scale=np.max(abs(o)); dif=lambda a,b:float(np.max(abs(F[a][pol]-F[b][pol]))/scale)
        details[pol]=dict(cross=dif('galerkin','oracle'),oracle_last=dif('oracle','oracle_prev'),galerkin_last=dif('galerkin','galerkin_prev'))
        delta[pol]=max(details[pol].values())
    return F['oracle'],delta,details

def classify(d):
    truth,delta,detail=references(d['shape']); md=d.get('metadata',{}); t=d['target']; record=dict(shape=d['shape'],route=d['route'],target=t,n=d['count'],guard=d['margin_on_complex_max'],returned=d['returned'],reference_qualified=all(e<=.2*t for e in delta.values()),uncertainty=delta,ref_detail=detail,degree=md.get('polynomial_degree'),panels=md.get('panel_count'),adaptive=md.get('adaptive_mesh'),solve_wall=d['solve_wall'],peak_mib=d['peak_mib'])
    record['max_delta']=((md.get('mesh_convergence') or {}).get('complex_max_normalized'))
    recfile=ROOT/'results'/d['geometry'].replace('.geo','.host.json'); record.update(json.loads(recfile.read_text()) if recfile.is_file() else {})
    if not d['returned']:
        record.update(status='refused',reasons=d['exception']); return record
    obs=load_fields(ROOT/'results'/d['geometry'].replace('.geo','.npz')); difs={p:error(obs[p],truth[p]) for p in ('TE','TM')}; bounds={p:[max(0.,(err-delta[p])/(1+delta[p])),(err+delta[p])/(1-delta[p])] for p,err in difs.items()};record.update(errors=difs,intervals=bounds)
    if not record['reference_qualified']: status='unqualified_reference'
    elif any(lo>t for lo,hi in bounds.values()):status='wrong'
    elif all(hi<t for lo,hi in bounds.values()):status='inside'
    else:status='threshold_unresolved'
    record.update(status=status);return record

if __name__=='__main__':
    rows=[]
    for f in sorted((ROOT/'results').glob('*.json')):
        if not f.name.endswith('.host.json'):
            rows.append(classify(json.loads(f.read_text())))
    (ROOT/'summary.json').write_text(json.dumps(rows,indent=1)+'\n');print({k:sum(r['status']==k for r in rows) for k in set(r['status'] for r in rows)})
