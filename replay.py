"""Untimed CPU-budget replays. Match whole-sweep digests and check every equation."""
import os,json,gzip,sys,hashlib
from pathlib import Path
from collections import defaultdict
from unittest.mock import patch
import numpy as np
from work import grid, options, setup
from campaign import save, errors
from ghost_backend.twod import solver
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.preparation import preparation_scope, sweep_mesh_scope
from ghost_backend.execution.options import execution_scope
from ghost_backend.linalg import sweep

def sha(x):
    return hashlib.sha256(x.tobytes()).hexdigest()

def one(key,f,cpus,table,backend='cpu'):
    snapshot,directory,units=setup(key)
    opts=options()
    if cpus==0:
        opts.update(assembly_threads=1,blas_threads=1,factorization='dense',rhs_compression='off',
                    dense_residual_storage='memory')
    if backend=='cpu_compressed':
        opts.update(factorization='compressed')
    hashes=[]
    mesh=solver._build_linear_coupled_infos
    solve=sweep.solve
    batches=[]
    checks=defaultdict(list)

    def trace(m,*args,**kw):
        h=hashlib.sha256(np.array([n.xy for n in m.nodes],dtype='<f8').tobytes())
        h.update(np.array([(e.seg_type,e.ibc_flag,e.pos_mat,e.neg_mat,*e.node_ids) for e in m.elements],
                          dtype='<i8').tobytes())
        hashes.append(h.hexdigest())
        return mesh(m,*args,**kw)

    def capture(factor,rhs,*args,**kw):
        result=solve(factor,rhs,*args,**kw)
        assert result.shape==rhs.shape and np.isfinite(result).all()
        i=len(batches)
        if cpus==0:
            for grant,(ms,bx) in table.items():
                b,x=bx[i]
                np.testing.assert_allclose(rhs,b,rtol=1e-13,atol=0.,equal_nan=False)
                physical,scaled=factor.backward_errors_by_column(x,rhs,rhs-factor.a@x)
                checks[grant].append(dict(size=x.shape[1],x=sha(x),b=sha(b),
                     physical=float(physical.max()),scaled=float(scaled.max()),
                     over=int(((physical>1e-12)|(scaled>1e-12)).sum())))
        batches.append((rhs.copy(),result.copy()))
        return result

    with patch.object(sweep,'solve',capture),patch.object(solver,'_build_linear_coupled_infos',trace), \
         execution_scope(opts,limit_blas=True,assembly_threads=cpus or 1),preparation_scope(), \
         sweep_mesh_scope(grid(key)),compact_samples():
        result=solver.solve_monostatic_rcs_2d(snapshot,[f],list(range(361)),geometry_units=units,
              material_base_dir=directory,strict_quality_gate=True,compute_condition_number=True)
    m=result['metadata']
    assert m['linear_backend']==backend and m['quality_gate']['passed']
    assert len(set(hashes))==1 and [b.shape[1] for b,x in batches]==[256,105,256,105]
    assert all(ms==hashes[0] for ms,bx in table.values())
    if cpus:table[cpus]=(hashes[0],batches)
    values=result['samples']
    assert [(t['frequency_ghz'],t['theta_inc_deg'],t['polarization']) for t in values]==[
        (f,i,pol) for i in range(361) for pol in ('VV','HH')]
    z=np.array([complex(t['rcs_amp_real'],t['rcs_amp_imag']) for t in values]).reshape(361,2)
    assert np.isfinite(z).all()
    return z,checks

def case(key,rows):
    bygrants=defaultdict(list)
    for r in rows:
        grants=tuple(next((w['cpus'] for w in r['workers'] if w['f']==f and not w.get('deferred')),4) for f in grid(key))
        bygrants[grants].append(r)
    solutions=defaultdict(list)
    dense=[]
    at=[]
    for idx,f in enumerate(grid(key)):
        table={}
        cpus=sorted(set(plan[idx] for plan in bygrants))
        for c in cpus:
            kinds={r['points'][idx]['backend'] for plan,runs in bygrants.items() if plan[idx]==c for r in runs}
            assert len(kinds)==1
            z,_=one(key,f,c,table,kinds.pop())
            solutions[f,c]=z
        ref,checks=one(key,f,0,table)
        dense.append(ref)
        at.append(dict(f=f,mesh=table[cpus[0]][0],checks=dict(checks)))
    out=[]
    for plan,records in bygrants.items():
        x=np.stack([solutions[f,c] for f,c in zip(grid(key),plan)])
        out.append(dict(grants=plan,arms=[r['arm'] for r in records],digest=sha(x),
            matched=sum(r['digest']==sha(x) for r in records),diff=[errors(z,y) for z,y in zip(x,dense)]))
    print(key,[(a['grants'],a['matched'],len(a['arms'])) for a in out],flush=True)
    return dict(case=key,points=at,ref=sha(np.stack(dense)),plans=out)

if __name__=='__main__':
    assert __debug__
    rows=defaultdict(list)
    for z in map(json.loads,gzip.open(sys.argv[1])):
        rows[z['case']].append(z)
    with Path(sys.argv[2]).open('xb') as out:
        for key in (sys.argv[3:] or rows):
            save(out,case(key,rows[key]))
