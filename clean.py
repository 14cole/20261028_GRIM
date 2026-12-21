"""Uninstrumented reruns of skew and dense refinement. Validation draws match probe.py."""
from probe import ROOT,sketch,solver,sweep,h,execution_scope,automatic_options,compact_samples,sha,START
import numpy as np,sys,time,json,os,types,resource

def solve(tag,mode,rep,n):
    dest=ROOT/'local'/tag
    dest.mkdir()
    os.environ['GHOST_HMATRIX_EXPERIMENT']='weighted' if mode=='w' else 'standard'
    h.secrets=types.SimpleNamespace(randbits=lambda bits:7300100+100*rep)
    if mode=='tail':h._truncation_fraction=lambda targets:.05
    if rep:
        make=h.HMatrixOperator.__init__
        def init(self,*a,**kw):
            kw['seed']=20261017+rep
            return make(self,*a,**kw)
        h.HMatrixOperator.__init__=init
    scene=sketch(n)
    dense=mode=='ref'
    opts=dict(automatic_options(5.0 if dense else 3.4),basis_order=1,assembly_threads=1,blas_threads=1,
        mesh_strategy='global',angle_batch_size=256,rhs_compression='off' if dense else 'auto')
    if dense:opts.update(factorization='dense',dense_residual_storage='memory')
    start=time.perf_counter()
    with execution_scope(opts,limit_blas=True),compact_samples():
        out=solver.solve_monostatic_rcs_2d(scene,[3.],list(range(361)),geometry_units='meters',
                strict_quality_gate=True,compute_condition_number=True)
    t=time.perf_counter()
    md=out['metadata']
    assert [(v['theta_inc_deg'],v['polarization']) for v in out['samples']]==[(a,p) for a in range(361) for p in ('VV','HH')]
    f=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in out['samples']],'<c16').reshape(361,2)
    assert md['quality_gate']['passed'] and np.isfinite(f).all() and md['dense_largest_system']==4*n
    assert md['linear_backend']==('cpu' if dense else 'cpu_hmatrix')
    if not dense:
        previous=dest.parent/(mode+(str(rep) if rep else ''))
        assert np.array_equal(f,np.load(previous/'fields.npy',allow_pickle=False))
    np.save(dest/'fields.npy',f,allow_pickle=False)
    data=dict(tag=tag,mode=mode,rep=rep,n=n*4,backend=md['linear_backend'],calls=md['dense_rhs_column_count'],
            peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,seconds=t-start,elapsed=t-START,
            stages=md['runtime_profile']['stage_seconds'],fields=sha(f),condition=md['condition_est_max'],
            quality=md['quality_gate']['passed'],parts=[{k:v['compressed'][k] for k in
              ('max_rank','geometry_coefficients','retained_bytes','dense_interaction_lists')} for v in md.get('compressed_factors',[]) or []])
    (dest/'stats.json').write_text(json.dumps(data,allow_nan=False)+'\n')
    print(tag,round(t-start,3),data['peak'],sha(f)[:15],flush=True)
if __name__=='__main__':solve(*sys.argv[1:3],int(sys.argv[3]),int(sys.argv[4]))
