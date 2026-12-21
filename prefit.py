"""Separate probe of selective fitting on strongly imbalanced far lists."""
import inspect,hashlib,sys
from pathlib import Path
import numpy as np
import trial,localfix

def mixed(targets,scales,a,b,columns):
    # Net additional weights span a factor two only if local peaks differ
    # by at least a factor four. Capping is inherited from the parent fit.
    for t,(r,c) in zip(targets,scales):
        for w in (r[a:b]/t.compression_rows[a:b], c[columns]/t.compression_columns[columns]):
            if w.max()>=2*w.min():return True
    return False

def install(h,arm):
    assert arm=='select'
    assert hashlib.sha256(Path(h.__file__).read_bytes()).hexdigest()=='33174230a303396074bddde4b4a7f4f691f356f454b784706c5a6e483c29c50b'
    src=inspect.getsource(h._assemble)
    seg='        def fit(k, check, guess, projection=None):'
    assert src.count(seg)==1
    old='            m, w = b - a, len(columns)'
    fragment=src[src.index(seg):]
    assert fragment.count(old)==1
    src=src.replace(seg,"""        def fit(k, check, guess, projection=None, all_scales=fit_scales, paired=paired_densities,
                allowed=svd_fraction):""")
    src=src.replace(old,old+"""
            use = _mixed(targets,all_scales,a,b,columns)
            _rec(screen=1,hot=int(use))
            paired_densities = use and paired
            fit_scales = all_scales if use else [(t.compression_rows,t.compression_columns) for t in targets]
            svd_fraction = allowed if use or not paired else .5
""")
    env=dict(vars(h),_rec=localfix.record,_mixed=mixed)
    exec(src,env)
    h._assemble=env['_assemble']

if __name__=='__main__':
    # Plan under the existing weighted allowance in every case.
    import os
    localfix.install=install
    original=trial.execution_scope
    def scope(*args,**kw):
        os.environ['GHOST_HMATRIX_EXPERIMENT']='weighted'
        return original(*args,**kw)
    trial.execution_scope=scope
    trial.entry(sys.argv[1],'select',int(sys.argv[2]),sys.argv[3],sys.argv[4])
