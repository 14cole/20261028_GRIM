"""One research-only repair in a disposable solve. Stop on a second failure."""
import sys,json,hashlib,os,resource,time,math
from types import SimpleNamespace
from pathlib import Path
import numpy as np
from run import setup,solver,execution_scope,automatic_options,compact_samples
from ghost_backend.compressed import hmatrix as hm
from validate import compare
from unittest.mock import patch
V=Path(os.environ['V'])
s,d,u=setup('foil')
sha=hashlib.sha256(json.dumps({k:v for k,v in s.items() if k!='source_path'},sort_keys=True).encode()).hexdigest()
assert sha=='339683f54d182d3b9450963e605479197142cbfc957bbaa3cf9fde3cb109084d'
log={'sha':sha,'records':[]}
name=sys.argv[1]
seed=1108550776434041670 if name=='repair' else 777
orig=hm.HMatrixOperator._validate
def sample(op,note):
    rec=dict(label=note,seed=op.validation_seed,pol=op.oracle.pol,n=op.n,
             phys=op.sampled_row_error,scaled=op.scaled_sampled_row_error,rows=len(op.sample_rows))
    print(rec,flush=True)
    log['records'].append(rec)
def save():
    (V/('air-'+name+'.json')).write_text(json.dumps(log,default=int))
class Halt(BaseException):pass
def validate(op):
    try:
        orig(op)
    except hm.HMatrixRejected:
        sample(op,'reject');save()
        if 'retry' in log or op.validation_seed is None or name!='repair':raise Halt()
        start=time.perf_counter()
        op.verify_integrity('before experimental retry')
        idx=op.sampled_row_errors.argmax()
        if op.sampled_row_errors[idx]<=hm.OPERATOR_ERROR_LIMIT:raise Halt()
        pos=int(op.sample_rows[idx])
        pieces=[]
        for b in op.far:
            if b.start<=pos<b.stop:
                x=abs(op.sample_values[idx,b.columns]-b.values(np.array([pos-b.start]))[0])
                pieces.append((float(x.sum()/op.operator_norm),b))
        ratio,b=max(pieces,key=lambda item:item[0])
        entries=(b.stop-b.start)*len(b.columns)
        if entries>524288 or ratio<.8*op.sampled_row_error:raise Halt()
        before=op.bytes
        with hm._cross_allocation(96*entries+2**20):
            fetch=hm._Fetcher(op.oracle,op.order,op.checkpoint)
            exact,=fetch(np.arange(b.start,b.stop),b.columns)
            z=hm.BlockRow(b.row,b.start,b.stop,b.ranges,exact,None,2)
            if not np.array_equal(z.columns,b.columns):raise Halt()
            # Reserve the entire replacement while the old object is alive.
            op._reserve(z.nbytes)
            oldsize=b.nbytes
            op.verify_integrity('before experimental replacement')
            op.far.remove(b);op.dense_far.append(z)
            op.dense_far_rows+=1
            op._block_layout=op._layout()
            op._index()
            op._norms()
            op.verify_integrity('after experimental replacement')
        log['retry']=dict(entries=entries,oldsize=oldsize,allocated=z.nbytes,
            fraction=ratio/op.sampled_row_error,rank=b.rank,cluster=b.row,row=int(op.order[pos]),
            reserve_after=op.bytes,elapsed=time.perf_counter()-start)
        save()
        orig(op)
        sample(op,'same_draw')
        # Additional exact holdouts. Restore the triggering draw for the downstream solves.
        queries=[]
        for probe in (777,1751,seed):
            with patch.object(hm,'secrets',SimpleNamespace(randbits=lambda _:probe)):
                hm._sample(op.oracle,[op],queries.append,validation=True)
            try:orig(op)
            except hm.HMatrixRejected:
                sample(op,'independent_reject');save();raise Halt()
            sample(op,'repeat' if probe==seed else 'extra')
        log['retry'].update(total=time.perf_counter()-start,extra_entries=sum(c[1] for c in queries))
        save()
    else:sample(op,'ok')
hm.HMatrixOperator._validate=validate
hm.secrets=SimpleNamespace(randbits=lambda _:seed)
cfg=dict(automatic_options(12.),assembly_threads=4,blas_threads=4,basis_order=1,mesh_strategy='global',factorization='automatic',angle_batch_size=256,rhs_compression='auto')
t=time.perf_counter()
with execution_scope(cfg,limit_blas=True),compact_samples():
    r=solver(s,[8.],list(range(361)),geometry_units=u,material_base_dir=d,strict_quality_gate=True,compute_condition_number=True)
m=r['metadata']
x=np.array([complex(y['rcs_amp_real'],y['rcs_amp_imag']) for y in r['samples']]).reshape(361,2)
log.update(time=time.perf_counter()-t,backend=m['linear_backend'],gate=m['quality_gate']['passed'],
   rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,condition=m['condition_est_max'],
   fields=hashlib.sha256(x.tobytes()).hexdigest(),events=[{k:q['compressed'].get(k) for k in ('max_rank','retained_bytes','geometry_coefficients','tolerance')} for q in m.get('compressed_factors',[])])
tmp=V/('air-'+name+'.npy')
np.save(tmp,x)
if name=='control':log['agreement']=compare(np.load(V/'air-repair.npy'),x)
save()
print('finished',log['backend'],log['gate'],log['time'],flush=True)
