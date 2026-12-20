"""Portable correctness smoke test on two GHOST trees, without pool timing or worker selection."""
import json
import os
from pathlib import Path
import sys
import subprocess
import tempfile
import hashlib

src=Path(__file__).resolve().parent
def worker(root,destination,candidate):
    sys.path.insert(0,str(root))
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d as solver
    from ghost_backend.execution.options import automatic_options
    from ghost_backend.twod.assembly.native import near, library_path
    import numpy as np
    assert Path(near.__file__).resolve().is_relative_to(root)
    calls={'p1_touching':0,'p1_fixed':0}
    if candidate:
        if near._p1_functions() is None:raise RuntimeError('New native exports not loaded.')
        def instrument(name):
            orig=getattr(near,name)
            def count(*args,**kw):
                result=orig(*args,**kw)
                if result is not None:calls[name]+=1
                return result
            setattr(near,name,count)
        for name in calls:instrument(name)
    data={}
    for name in ('magnet','coat','pair'):
        inputs,materials=load_geometry_snapshot(str(src.parent/'fixtures'/(name+'.geo')),{})
        for setting in ('dense','compressed'):
            opts=dict(automatic_options(4.),assembly_threads=1,blas_threads=1,
                      factorization=setting,mesh_strategy='global')
            result=solver(inputs,[5.0],list(range(361)),geometry_units='meters',
                material_base_dir=materials,execution_options=opts,strict_quality_gate=True,
                compute_condition_number=True)
            assert result['metadata']['quality_gate']['passed']
            z=np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in result['samples']])
            assert z.shape==(722,) and np.isfinite(z).all()
            data[name+'-'+setting]=z.reshape(361,2)
    if candidate and not all(calls.values()):raise AssertionError(calls)
    np.savez(destination,**data)
    print(json.dumps(dict(candidate=candidate,calls=calls,library_sha=hashlib.sha256(library_path('near').read_bytes()).hexdigest())))
def main(left,right):
    import numpy as np
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',GHOST_2D_MIRROR_LU='0')
    with tempfile.TemporaryDirectory() as tmp:
        refs=[]
        for flag,tree in enumerate((left,right)):
            out=Path(tmp)/f'{flag}.npz'
            subprocess.run([sys.executable,'-IB',__file__,'worker',tree,str(out),str(flag)],env=env,check=True)
            with np.load(out) as raw:
                refs.append({k:raw[k] for k in raw.files})
        for key,z in sorted(refs[0].items()):
            new=refs[1][key]
            dense=refs[0][key.split('-')[0]+'-dense']
            def metric(other):
                return float(np.max(abs(new-other)/np.max(abs(other),axis=0)))
            print(json.dumps(dict(case=key,exact=new.tobytes()==z.tobytes(),vs_same=metric(z),vs_dense=metric(dense))))
            if metric(z)>1e-10 or metric(dense)>1e-10:raise ArithmeticError(key)
if __name__=='__main__':
    if sys.argv[1]=='worker':worker(Path(sys.argv[2]).resolve(),Path(sys.argv[3]),bool(int(sys.argv[4])))
    else:main(*sys.argv[1:])
