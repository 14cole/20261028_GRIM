import json, sys, os
from pathlib import Path
import numpy as np
from material import setup, solver, fs, execution_scope, compact_samples, automatic_options, run_fresh
from auditjob import capture

def run(case):
    rec=json.loads(Path('raw',case+'-main1.json').read_text())
    s,d,u=setup(rec['name'])
    if 'size' in rec['parameters']:
        for seg in s['segments']:seg['properties'][1]=rec['parameters']['size']
    opts=dict(automatic_options(rec['budget']),assembly_threads=4,blas_threads=4,
              mesh_strategy='global',angle_batch_size=256,rhs_compression='auto',factorization='automatic')
    args=dict(geometry_snapshot=s,material_base_dir=d,geometry_units=u,frequencies_ghz=rec['f'],
              elevations_deg=list(np.arange(361,dtype=float)),strict_quality_gate=False,compute_condition_number=True)
    submit=fs.ProcessPoolExecutor.submit
    def trace(self,fn,*args,**kw):
        return submit(self,capture if fn is fs._compute else fn,*args,**kw)
    fs.ProcessPoolExecutor.submit=trace
    # A real worker may refuse a grant. Capture the parent's final retry, too.
    from unittest.mock import patch
    from ghost_backend.linalg import sweep
    old=sweep.solve
    parent=[]
    def parent_solve(factor,b,*args,**kw):
        before=b.copy()
        x=old(factor,b,*args,**kw)
        parent.append((before,x.copy()))
        return x
    def done(freq,record):
        if not parent:return
        folder=Path(os.environ['CAPTURE'])/str(freq)
        folder.mkdir(exist_ok=True)
        assert sum(x.shape[1] for _,x in parent)==722
        for j,(b,x) in enumerate(parent):
            np.savez(folder/f'{j:03}.npz',b=b,x=x)
        parent.clear()
    with execution_scope(opts,limit_blas=True),compact_samples(),patch.object(sweep,'solve',parent_solve):
        out=run_fresh(solver,args,opts,'double',False,frequency_workers='auto',on_frequency_complete=done)
    assert not parent
    fields=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in out['samples']]).reshape(len(rec['f']),361,2)
    assert out['metadata']['quality_gate']['passed']
    np.save(Path(os.environ['CAPTURE'])/'fields.npy',fields)
    print(case,'captured',out['metadata']['frequency_execution'].get('maximum_active_workers'),flush=True)
if __name__=='__main__':run(sys.argv[1])
