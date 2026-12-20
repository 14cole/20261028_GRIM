"""One isolated research trial. Save coefficient blocks or evaluate dense residuals."""
import os,sys,time,json,hashlib
from pathlib import Path
for k in list(os.environ):
    if k.startswith('GHOST_'):os.environ.pop(k)
root,case,method,tag,*args=sys.argv[1:]
op=dict(s.split('=',1) for s in args)
threads=int(op.get('t','1'))
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]=str(threads)
import numpy as np
def peak_mib():
    if sys.platform == 'win32':
        import psutil
        info=psutil.Process().memory_info()
        rec['peak_pagefile_MiB']=info.peak_pagefile/2**20
        return info.peak_wset/2**20
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(2**20 if sys.platform=='darwin' else 1024)

sys.path.insert(0,str(Path(root).resolve()/'tools/GHOST/scripts'))
import benchmark_twod_asymmetric as b
from ghost_backend.execution.options import validate_options
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.compressed import hmatrix as hm
from ghost_backend.compressed.hmatrix_factor import HMatrixSystem
mode=method if method in ('weighted','both','contact') else 'standard'
os.environ.update(GHOST_2D_MIRROR_LU='0',GHOST_HMATRIX_EXPERIMENT=mode,GHOST_HMATRIX_COATING_ACCURACY='tight' if method=='tight' else 'standard')
import controls, shell
controls.seed(hm,op)
if 'floor65' in op:
    # One case-specific counterfactual. Both allocation and forecast read this value.
    assert not method=='dense' and case=='speck_730_2560' and hm.SAMPLE_MIN_ROWS==64
    hm.SAMPLE_MIN_ROWS=65
if 'proj' in op:os.environ['GHOST_HMATRIX_PROJECTION_CHECK']='1'
from types import SimpleNamespace
import random
# Reproducible validation row stream for paired comparisons in this harness only.
hm.secrets=SimpleNamespace(randbits=random.Random(int(op.get('seed',923641))).getrandbits)

_, e, n = case.split('_')
if case.startswith('circle_'):
    s,d,f,u=shell.geometry(b,int(e),int(n))
else:
    import cases
    s,d,f,u=cases.shape(b,case)
deg=1
dense=method=='dense'
diag=bistatic=False
angles=list(range(361))
settings=validate_options(dict(assembly_threads=threads,blas_threads=threads,basis_order=deg,mesh_strategy='global',
     factorization='dense' if dense else 'compressed',angle_batch_size=int(op.get('batch','256')),rhs_compression=op.get('rhs','off'),dense_residual_storage='auto'))
rec=dict(tree=op.get("name",Path(root).name),case=case,method=method,tag=tag,options=op,f=f,p=deg,angles=len(angles),snapshot=hashlib.sha256(json.dumps({k:v for k,v in s.items() if k!='source_path'},sort_keys=True,separators=(',',':')).encode()).hexdigest(),models=[],builds=[],checks={})

if not dense:
    if 'variant' in op: controls.tune(hm,op['variant'],rec.setdefault('test_variant',{}))
    if 'nested_flux' in op: controls.nested_flux(rec)
    import trace_fit
    trace_fit.install(hm,rec)
raw=Path('raw')
raw.mkdir(exist_ok=True)
streams={t:open(file,'rb' if dense else 'xb',buffering=0) for t,file in json.loads(os.environ['TRACES']).items()}
idx=0
if dense:
    from dual import Audit
    probe=Audit()
    from ghost_backend.linalg.dense import DenseFactor
    orig_dense=DenseFactor.__init__
    rec['dense_summary']=[]
    def dense_hook(self,*a,**kw):
        orig_dense(self,*a,**kw)
        rec['dense_summary'].append(self.event)
    DenseFactor.__init__=dense_hook
if 'save' in op or 'refs' in op:
    orig=b.sweep.solve
    def solve(fac,rhs,*args,**kw):
        global idx
        x=orig(fac,rhs,*args,**kw)
        if 'refs' in op:
            probe.prepare(fac,x,rhs,idx)
            for z in streams:
                block=streams[z]
                assert block.read(32)==hashlib.sha256(rhs.tobytes()).digest()
                v=np.load(block,allow_pickle=False)
                residual=rhs-fac.a@v
                ph,eq=fac.backward_errors_by_column(v,rhs,residual)
                if 'split' in op:
                    hr=np.load(block,allow_pickle=False)
                    opr=residual-hr
                    probe.record(z,v,hr,opr)
                    hp,he=fac.backward_errors_by_column(v,rhs,hr)
                    ap,ae=fac.backward_errors_by_column(v,rhs,opr)
                    rr=abs(opr)/fac._condition_scaling[0][:,None]
                    j=int(np.argmax(eq))
                    active=np.any(rhs!=0,axis=1)
                    ranked=np.argsort(-rr[:,j])
                    rec.setdefault('analysis',{}).setdefault(z,[]).append(dict(
                        columns=len(ph),zero_rows=int(sum(~active)),j=j,ret_p=max(hp),ret_e=max(he),op_p=max(ap),op_e=max(ae),
                        full_e=max(eq),full_p=max(ph),weak_ratio=rr[~active,j].sum()/max(rr[:,j].sum(),np.finfo(float).tiny),
                        peak_row=int(np.unravel_index(np.argmax(abs(residual)),residual.shape)[0]),
                        top=[[int(i),float(rr[i,j]/max(rr[:,j].sum(),np.finfo(float).tiny)),float(fac._condition_scaling[0][i])] for i in ranked[:8]]))
                    del rr,hr,opr
                del residual
                assert np.isfinite(ph).all() and np.isfinite(eq).all()
                rec['checks'].setdefault(z,[]).append([ph.tolist(),eq.tolist()])
        else:
            streams[tag].write(hashlib.sha256(rhs.tobytes()).digest())
            np.save(streams[tag],x,allow_pickle=False)
            if 'split' in op: np.save(streams[tag],rhs-fac.a.matmul(x),allow_pickle=False)
        idx+=1
        return x
    b.sweep.solve=solve
start=time.perf_counter();cpu=time.process_time()
with b.execution_scope(settings,limit_blas=True),b.compact_samples(),linear_precision(op.get('prec','double')):

    res=b.solve_monostatic_rcs_2d(s,[f],angles,geometry_units=u,material_base_dir=d,strict_quality_gate=False,compute_condition_number=True)
elapsed=time.perf_counter()-start
m=res['metadata'];fields=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in res['samples']]).reshape(-1,1 if 'pol' in op else 2)
if 'pol' in op:
    assert [v['theta_inc_deg'] for v in res['samples']]==angles
else:assert [(v['theta_scat_deg' if bistatic else 'theta_inc_deg'],v['polarization']) for v in res['samples']]==[(i,pol) for i in angles for pol in ('VV','HH')]
assert np.isfinite(fields).all()
rec.update(seconds=elapsed,cpu=time.process_time()-cpu,rss=peak_mib(),backend=m['linear_backend'],dofs=m['dense_largest_system'],cond=m['condition_est_max'],gate=m['quality_gate']['passed'],stages=m['runtime_profile']['stage_seconds'],digest=hashlib.sha256(fields.tobytes()).hexdigest())
if not dense:
    cs=m['compressed_factors']
    rec['operators']=[{k:v for k,v in c['compressed'].items() if type(v) in (int,bool,float,str)} for c in cs]
    rec.update(irank=max(q['max_rank'] for c in cs for q in c['preconditioners']),requests=sum(c['compressed'].get('geometry_coefficients',0) for c in cs),fit=[c['compressed'].get('experiment') for c in cs])
    rec['sample']=[{k:v for k,v in c.items() if 'sample' in k} for c in cs]
    for key in ('gmres_columns','refinement_steps','factorizations','max_refinements'):
        rec[key]=sum(q.get(key,0) for q in cs)
    rec['paired']=[q['compressed'].get('paired_density_sampling') for q in cs]
    rec['val_seed']=[q['compressed'].get('validation_seed') for q in cs]
    rec["route"]=[q["compressed"].get("automatic_contact") for q in cs]

    rec['fitlog']=[q['compressed'].get('tolerance') for q in cs]
    rec['max_backward']=max(q.get('max_backward_error',0) for q in cs)
if dense:
    rec['dense_summary']=[{k:v for k,v in e.items() if k in ('factor_variant','factor_rebuilds','factor_fallback','factorizations','max_backward_error','unknowns','used')} for e in rec['dense_summary']]

if not dense:rec['refine']=[{k:q[k] for k in q if k.startswith(('retained_','sheet_corrected')) and isinstance(q[k],(int,float))} for q in cs]
for stream in streams.values():
    if dense and 'pol' not in op:assert not stream.read(1)
    stream.close()
if not dense:
    rec['build_peaks']=[q['construction']['peak_accounted_build_bytes'] for c in cs for q in c['preconditioners'] if 'construction' in q]
    rec['sweep']=[dict((k,p) for k,p in c.get('sweep_compression',{}).items() if isinstance(p,(int,float,bool))) for c in cs]

if dense:probe.save(fields)
np.save(raw/(tag+'.npy'),fields)
(raw/(tag+'.json')).write_text(json.dumps(rec,default=lambda x:x.item(),allow_nan=False))
print(tag,rec['backend'],rec['gate'],rec['dofs'],round(elapsed,2),round(rec['rss']),rec.get('irank'),rec.get('requests'),len(rec['models']),rec.get('fit'),rec.get('refinement_steps'),rec.get('factorizations'),flush=True)
