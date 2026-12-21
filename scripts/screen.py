"""Offline screen only. Stop before factorization of any sampled H-matrix."""
import os,sys,time,resource,json,hashlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from run import setup,solver,execution_scope,automatic_options,compact_samples
from ghost_backend.compressed import hmatrix as hm

def foil():
    s,d,u=setup('foil')
    sha=hashlib.sha256(json.dumps({k:v for k,v in s.items() if k!='source_path'},sort_keys=True).encode()).hexdigest()
    assert sha=='339683f54d182d3b9450963e605479197142cbfc957bbaa3cf9fde3cb109084d'
    return s,d,u
def request(ghz,threads=1):
    s,d,u=foil()
    cfg=dict(automatic_options(12.),assembly_threads=threads,blas_threads=threads,basis_order=1,
             mesh_strategy='global',factorization='automatic',angle_batch_size=256,rhs_compression='auto')
    with execution_scope(cfg,limit_blas=True),compact_samples():
        return solver(s,[float(ghz)],list(range(361)),geometry_units=u,material_base_dir=d,strict_quality_gate=True,compute_condition_number=True)
class EndScreen(BaseException): pass
def run(freq,out):
    original=hm._sample
    start=time.perf_counter()
    record=dict(freq=freq,tests=[])
    def screen(oracle,targets,count,*,validation=False):
        if not validation:return original(oracle,targets,count)
        first=targets[0]
        assert len(targets)==2
        record.update(n=first.n,route='paired',calibration=[[t.sampled_row_error,t.scaled_sampled_row_error] for t in targets],
            samples=len(first.sample_rows),built=time.perf_counter()-start)
        for t in targets:t.verify_integrity('pre-screen')
        rng=np.random.default_rng((34017,freq))
        draws=[int(v) for v in rng.integers(0,2**63-1,16)]
        draws+=[777,1108550776434041670]
        for seed in draws:
            ev=dict(seed=seed)
            with patch.object(hm,'secrets',SimpleNamespace(randbits=lambda n:seed)):
                original(oracle,targets,lambda q:None,validation=True)
            for t in targets:
                fail=False
                try:t._validate()
                except hm.HMatrixRejected:fail=True
                assert np.isfinite(t.scaled_sampled_row_error+t.sampled_row_error)
                ev[t.oracle.pol]=[t.sampled_row_error,t.scaled_sampled_row_error,fail,
                        int(t.order[t.sample_rows[t.sampled_row_errors.argmax()]])]
            record['tests'].append(ev)
        for t in targets:t.verify_integrity('post-screen')
        raise EndScreen
    try:
        with patch.object(hm,'_sample',screen):
            r=request(freq)
            m=r['metadata']
            record.update(n=m['dense_largest_system'],route=m['linear_backend'],gate=m['quality_gate']['passed'])
    except EndScreen:pass
    record.update(seconds=time.perf_counter()-start,peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    out.write_text(json.dumps(record,allow_nan=False,indent=1)+'\n')
    print(freq,record['route'],record['n'],round(record['seconds'],2),
          sum(t['TE'][2] or t['TM'][2] for t in record['tests'][:16]),flush=True)
if __name__=='__main__':
    f=int(sys.argv[1])
    run(f,Path(sys.argv[2]))
