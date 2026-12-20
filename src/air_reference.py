"""Same mesh, unmodified main, one thread, dense LU and no angular compression."""
import json, sys
import numpy as np
from unittest.mock import patch
from pathlib import Path
from run import solver,execution_scope,automatic_options,compact_samples,setup
from validate import compare
from ghost_backend.twod.preparation import sweep_mesh_scope
from ghost_backend.linalg import sweep

def calc(f):
    s,d,u=setup('foil')
    cases={k:json.loads(Path('raw',f'air-{k}.json').read_bytes()) for k in ('main','main2','native','both','both2')}
    settings=dict(automatic_options(10.),assembly_threads=1,blas_threads=1,
                  angle_batch_size=256,factorization='dense',mesh_strategy='global',rhs_compression='off')
    scores=[]
    def direct(factor,b,*a,**kw):
        x=factor.solve(b)
        ph,eq=factor.backward_errors_by_column(x,b,b-factor.a@x)
        scores.append([b.shape[1],float(max(ph)),float(max(eq))])
        return x
    with execution_scope(settings,limit_blas=True),compact_samples(),sweep_mesh_scope(list(range(1,11))),patch.object(sweep,'solve',direct):
        data=solver(s,[f],list(range(361)),geometry_units=u,material_base_dir=d,
            compute_condition_number=True,strict_quality_gate=True)
    assert data['metadata']['quality_gate']['passed']
    n=data['metadata']['dense_largest_system']
    assert sum(r[0] for r in scores)==722
    reference=np.array([complex(t['rcs_amp_real'],t['rcs_amp_imag']) for t in data['samples']]).reshape(361,2)
    metrics={}
    for k,r in cases.items():
        assert n==next(j['n'] for j in r['finished'] if j['f']==f)
        metrics[k]=compare(np.load(f'raw/air-{k}.npy')[f-1],reference)
    out=dict(ghz=f,n=n,checks=scores,metrics=metrics)
    Path('tables',f'air-lu-{f}.json').write_text(json.dumps(out,allow_nan=False)+'\n')
    print(f,n,metrics['both']['field'],flush=True)
if __name__=='__main__':calc(int(sys.argv[1]))
