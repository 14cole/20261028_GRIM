"""Stop exactly after the paired 8 GHz held-out validation. No solve or recovery."""
import sys,json,hashlib,os,time,resource
from types import SimpleNamespace
from pathlib import Path
import numpy as np
from run import setup,solver,execution_scope,automatic_options,compact_samples
from ghost_backend.compressed import hmatrix as hm
from policy import install
rule=sys.argv[1]
os.environ['GHOST_HMATRIX_EXPERIMENT']='standard'
counts=install(hm,rule)
s,d,u=setup('foil')
seed=1108550776434041670
log=dict(fixture=hashlib.sha256(json.dumps({k:v for k,v in s.items() if k!='source_path'},sort_keys=True).encode()).hexdigest(),seed=seed,rule=rule,observations=[],counts=counts)
class StopProbe(BaseException):pass
def draw(n):
    assert n==63
    return seed
hm.secrets=SimpleNamespace(randbits=draw)
original=hm.HMatrixOperator._validate
def inspect_op(op):
    outcome='pass'
    try:original(op)
    except hm.HMatrixRejected as e:outcome=str(e)
    t=op.order[op.sample_rows]
    k=int(op.sampled_row_errors.argmax())
    rec=dict(phase=op.validation_seed is not None,pol=op.oracle.pol,n=int(op.n),rows=len(t),error=op.scaled_sampled_row_error,phys=op.sampled_row_error,worst_ph=int(t[k]),maxrank=max(b.rank or 0 for b in op.far),memory=sum(b.nbytes for b in op.near+op.far+op.dense_far),outcome=outcome)
    assert op.n==22794
    if rec['phase']:
        j=int(np.where(t==10051)[0][0])
        pos=int(op.sample_rows[j])
        rec['scaled_parts']=[]
        for b in op.far+op.near+op.dense_far:
            if b.start<=pos<b.stop:
                dif=abs(op.sample_values[j,b.columns]-b.values(np.array([pos-b.start]))[0])
                rec['scaled_parts'].append([int(b.row),b.kind,b.stop-b.start+0.,len(b.columns),b.rank,float((dif@op.compression_columns[b.columns])*op.compression_rows[pos]/op.compression_norm)])
        rec['sum_parts']=sum(z[-1]for z in rec['scaled_parts'])
    log['observations'].append(rec)
    print(rec,flush=True)
    if outcome!='pass' or sum(r['phase'] for r in log['observations'])==2:raise StopProbe
hm.HMatrixOperator._validate=inspect_op
cfg=dict(automatic_options(12.),assembly_threads=4,blas_threads=4,basis_order=1,mesh_strategy='global',factorization='automatic',angle_batch_size=256,rhs_compression='auto')
start=time.perf_counter()
try:
    with execution_scope(cfg,limit_blas=True),compact_samples():
        solver(s,[8.],list(range(361)),geometry_units=u,material_base_dir=d,strict_quality_gate=True,compute_condition_number=True)
except StopProbe:pass
else:raise AssertionError('Missed expected operator checks')
log.update(wall=time.perf_counter()-start,rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
Path(os.environ['V'],'wing-'+rule+'.json').write_text(json.dumps(log,default=int,allow_nan=False))
