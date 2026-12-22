"""Damage the actual saved operator, never the answer or reference. One solve per process."""
from pathlib import Path
import sys,json,types,time,gc,weakref
import numpy as np
sys.path.insert(0,'base')
import run,radial,panels
from ghost_backend.compressed import sharing as s
from ghost_backend.execution.errors import OperatorIntegrityError
root,kind,out=sys.argv[1:]
radial.install()
panels.install()
run.h.secrets=types.SimpleNamespace(randbits=lambda bits:4100500)
target=[]
ready=s.prepare
finish=s.finish
pack=s.pack
hits=[]
def faulty(*args):
    if kind=='decline':
        hits.append(kind)
        return False
    return ready(*args)
def low(*args):
    if kind=='alloc':
        hits.append(kind)
        raise MemoryError
    return pack(*args)
def after(left,right,late):
    finish(left,right,late)
    if getattr(right,'_cold',False):
        row=next(b for b in right.near if isinstance(b.u,s.Patch))
        target.append(weakref.ref(row.u))
        hits.append(kind)
        if kind=='changed':row.u.changed[0]+=1e-7
        if kind=='mask':row.u.mask[0]^=8
        if kind=='source':
            idx=np.flatnonzero(~np.unpackbits(row.u.mask,count=row.u.source.size).astype(bool))[0]
            row.u.source.ravel()[idx]+=1.e-5
        if kind in ('stop','refusal'):
            def fault(size):
                hits.append('restore')
                raise (KeyboardInterrupt if kind=='stop' else MemoryError)
            s.admit=fault
        if kind=='rebuild':
            s.before_rebuild(left)
            assert not right._cold
s.prepare=faulty
s.pack=low
s.finish=after
k='insert'
scene,path,unit,f,p=run.specimen(k)
opts=dict(run.automatic_options(2.),basis_order=p,mesh_strategy='global',angle_batch_size=256,assembly_threads=1,blas_threads=1,
          factorization='compressed',rhs_compression='auto')
got=None
digest=None
elapsed=time.perf_counter()
try:
    with run.execution_scope(opts,limit_blas=True),run.compact_samples():
        r=run.solver.solve_monostatic_rcs_2d(scene,[f],list(range(361)),geometry_units=unit,material_base_dir=path,
            strict_quality_gate=True,compute_condition_number=True)
except (Exception,KeyboardInterrupt) as exc:
    got=type(exc).__name__
else:
    y=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in r['samples']],'<c16').reshape(361,2)
    digest=run.sha(y)
expected={'mask':'OperatorIntegrityError','changed':'OperatorIntegrityError','source':'OperatorIntegrityError',
          'stop':'KeyboardInterrupt','refusal':'MemoryError'}.get(kind)
gc.collect()
cleanup=all(ref() is None for ref in target)
passed=(got==expected and bool(hits) and cleanup and (got is not None or digest==json.loads(Path('audit/insert/parent.json').read_bytes())['fields']))
if kind in ('stop','refusal'):passed &= 'restore' in hits
evidence=dict(kind=kind,hits=len(hits),expected=expected,observed=got,digest=digest,cleanup=cleanup,passed=passed,seconds=time.perf_counter()-elapsed)
print(kind,got,cleanup,passed,flush=True)
Path(out).write_text(json.dumps(evidence))
