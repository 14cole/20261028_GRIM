"""G2D-0049. Fresh single-frequency Linux probe, one process per mode."""
import hashlib, json, os, resource, sys, time, types
from pathlib import Path
START=time.perf_counter()
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'main/tools/GHOST'))
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.execution.options import automatic_options,execution_scope
from ghost_backend.twod import solver
from ghost_backend.twod.samples import compact_samples
from ghost_backend.compressed import hmatrix as h
from ghost_backend.linalg import sweep

def sketch(points=3000):
    # Re-encode the two seeded outlines and materials in Claude's 0041 control.
    angle,phase=np.random.default_rng(39013).uniform(-np.pi,np.pi,size=2)
    lines=['Title: skew12k']
    for props,a,b,phi,k,w,x,y in [
        ('3 1 0 5 0',.137,.098,0.,5,.053,0.,0.),
        ('5 1 0 5 4',.049,.016+.004*3,.71+phase,4,.12,.019,-.012)]:
        t=np.asarray(-2*np.pi*np.arange(points)/points,complex)
        r=1+w*(np.cos(k*t+phase)+.38*np.sin(3*t-.6))
        z=((a*r*np.cos(t)+1j*b*r*np.sin(t))*np.exp(1j*phi)+x+1j*y)*np.exp(1j*angle)
        lines+=['Segment: part%d'%len(lines),'properties: '+props]
        for p,q in zip(z,np.roll(z,-1)):
            lines.append(' '.join('%.16g'%c for c in (p.real,p.imag,q.real,q.imag)))
        lines.append('')
    lines+=['IBCS_Resistances:','10 constant 60 -15 0 0','11 constant 25 9 0 0',
        '20 linear 12 2 150 20','','Dielectrics:','1 3.4 -0.08 1 0','2 17 0 1 0',
        '3 2.2 -0.05 1.4 -0.03','4 9 -0.2 1 0','5 3.07 -0.063 1 0','']
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines)))
def sha(x):return hashlib.sha256(x.tobytes()).hexdigest()
def run(tag,mode,rep,threads):
    out=ROOT/'local'/tag
    out.mkdir(exist_ok=False,parents=True)
    ref=mode=='ref'
    if mode in ('w','wd','wt'):os.environ['GHOST_HMATRIX_EXPERIMENT']='weighted'
    else:os.environ['GHOST_HMATRIX_EXPERIMENT']='standard'
    if mode=='tail':h._truncation_fraction=lambda targets:.05
    if mode in ('fit','wt'):h.fit_tolerance=lambda oracle:1e-13
    seeds=[]
    def draw(bits):
        assert bits==63
        seeds.append(7300100+100*rep+len(seeds))
        return seeds[-1]
    h.secrets=types.SimpleNamespace(randbits=draw)
    if rep:
        init=h.HMatrixOperator.__init__
        def varies(self,*a,**kw):
            kw['seed']=20261017+rep
            return init(self,*a,**kw)
        h.HMatrixOperator.__init__=varies
    batches=[]
    orig=sweep.solve
    def capture(factor,rhs,*a,**kw):
        x=orig(factor,rhs,*a,**kw)
        i=len(batches)
        assert np.isfinite(x).all() and x.shape==rhs.shape
        row=dict(i=i,b=sha(rhs),x=sha(x),shape=list(rhs.shape))
        start=time.perf_counter()
        if not ref:
            op=factor.a
            row.update(seed=op.seed,tol=op.tolerance,tail=op.svd_fraction,weighted=op.tree.weighted)
            np.save(out/('x%d.npy'%i),x,allow_pickle=False)
            np.save(out/('hx%d.npy'%i),op.matmul(x),allow_pickle=False)
        else:
            from evaluate import check
            row['tests']=check(out,i,x,rhs,factor)
        row['observer']=time.perf_counter()-start
        batches.append(row)
        return x
    sweep.solve=capture
    mesh=[]
    build=solver._build_linear_coupled_infos
    def track(m,*a,**kw):
        sig=hashlib.sha256(np.array([n.xy for n in m.nodes],dtype='<f8').tobytes())
        sig.update(np.asarray([(e.seg_type,e.ibc_flag,e.pos_mat,e.neg_mat,*e.node_ids) for e in m.elements],dtype='<i8').tobytes())
        mesh.append(sig.hexdigest())
        return build(m,*a,**kw)
    solver._build_linear_coupled_infos=track
    opts=dict(automatic_options(13. if ref else 3.4),assembly_threads=threads,blas_threads=threads,
              basis_order=1,mesh_strategy='global',angle_batch_size=256,
              rhs_compression='off' if mode in ('ref','sd','wd') else 'auto')
    if ref:opts.update(factorization='dense',dense_residual_storage='memory')
    scene=sketch()
    start=time.perf_counter()
    with execution_scope(opts,limit_blas=True),compact_samples():
        z=solver.solve_monostatic_rcs_2d(scene,[3.],list(range(361)),geometry_units='meters',
            strict_quality_gate=True,compute_condition_number=True)
    wall=time.perf_counter()-start
    m=z['metadata']
    assert len(set(mesh))==1 and len(batches)==4
    assert [(r['frequency_ghz'],r['theta_inc_deg'],r['polarization']) for r in z['samples']]==[(3.,i,p) for i in range(361) for p in ('VV','HH')]
    x=np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in z['samples']],'<c16').reshape(361,2)
    assert np.isfinite(x).all()
    np.save(out/'fields.npy',x,allow_pickle=False)
    parts=[]
    for a in m.get('compressed_factors') or []:
        c=a['compressed']
        parts.append({k:c.get(k) for k in ('max_rank','geometry_coefficients','retained_bytes','dense_interaction_lists')})
    data=dict(tag=tag,mode=mode,rep=rep,threads=threads,n=m['dense_largest_system'],mesh=mesh[0],fields=sha(x),
      seeds=seeds,condition=m['condition_est_max'],quality=m['quality_gate']['passed'],backend=m['linear_backend'],
      calls=m['dense_rhs_column_count'],batches=batches,parts=parts,stages=m['runtime_profile']['stage_seconds'],
      solver=wall,elapsed=time.perf_counter()-START,peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    assert data['n']==12000 and data['quality'] and data['backend']==('cpu' if ref else 'cpu_hmatrix')
    (out/'stats.json').write_text(json.dumps(data,allow_nan=False)+'\n')
    print(tag,data['backend'],wall,data['peak'],data['condition'],sha(x)[:16],flush=True)
if __name__=='__main__':run(*sys.argv[1:3],int(sys.argv[3]),int(sys.argv[4]))
