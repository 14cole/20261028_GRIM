"""Full-column Linux test driver. A dense reference is used for measurement only."""
from pathlib import Path
import json,sys,os,hashlib,time,resource
from unittest.mock import patch
import numpy as np
from run import solver,automatic_options,execution_scope,compact_samples
from ghost_backend.linalg import sweep
from ghost_backend.linalg.workspace import equilibrated_backward_errors,equilibrated_scaling_and_norm_1
from ghost_backend.compressed import hmatrix
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from contrast import install,refinement
from validate import compare

def shape(n,core,kind):
    t=-2*np.pi*np.arange(n)/n
    def curve(r,skew,offset=(0.,0.),theta=0.):
        a=t+theta
        s=1+skew*(np.cos(3*a+.6)+.41*np.sin(5*a-.2))
        return offset+np.column_stack([r*np.cos(t)*s,r*np.sin(t)*s])@np.array([[1.,.13],[.07,.824]])
    outer=curve(.145,.126)
    inner=curve(.052,.08,(.028,-.017),1.4)
    if kind=='oval':
        theta=.61
        inner=np.column_stack([.062*np.cos(t),.026*np.sin(t)])@np.array([[np.cos(theta),np.sin(theta)],[-np.sin(theta),np.cos(theta)]])+[.016,-.004]
    if kind=='petal':
        inner=curve(.046,.24,(-.021,.023),-.8)
    if kind=='circle':
        outer=.10*np.column_stack([np.cos(t),np.sin(t)])
        inner=.045*np.column_stack([np.cos(t),np.sin(t)])
    lines=['Title: grain']
    for i,(tag,xy) in enumerate([('3 1 0 1 0',outer),('5 1 0 1 2',inner)]):
        lines+=['Segment: interface'+str(i),'properties: '+tag]
        for p,q in zip(xy,np.roll(xy,-1,axis=0)):
            lines.append(' '.join('%.16g'%v for v in (*p,*q)))
    shell='1 3.4 -0.08 1 0'
    fill=f'2 {core} 0 1 0'
    if kind=='dual':shell,fill='1 1 0 3.4 -0.08',f'2 1 0 {core} 0'
    if kind=='lossy':fill=f'2 {core} -4 1.3 -0.01'
    lines+=['','IBCS_Resistances:','','Dielectrics:',shell,fill,'']
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines)))

def digest(x):return hashlib.sha256(x.tobytes()).hexdigest()
def meas(x,b,r,scale,norm):
    physical=np.max(abs(r),axis=0)/(norm*np.max(abs(x),axis=0)+np.max(abs(b),axis=0))
    eq=equilibrated_backward_errors(x,b,r,scale)
    assert np.isfinite(eq).all() and np.isfinite(physical).all()
    return [float(max(physical)),float(max(eq)),int(sum(physical>1.e-12)),int(sum(eq>1.e-12))]
def run(desc,arm,fold,case,refdir,trial):
    n,core,kind,frequency,seed,degree,threads,rhs=desc.split(',')
    n,degree,core,threads,seed=int(n),int(degree),int(core),int(threads),int(seed)
    freq=float(frequency)
    data=shape(n,core,kind)
    events=install(hmatrix,refinement(arm),seed)
    direct=arm=='dense'
    opts=dict(automatic_options(8.),assembly_threads=threads,blas_threads=threads,basis_order=degree,
              mesh_strategy='global',factorization='dense' if direct else 'compressed',angle_batch_size=256,
              rhs_compression='off' if direct else rhs,dense_residual_storage='auto')
    path=Path(refdir)
    rec=dict(case=case,arm=arm,fold=fold,n=n,frequency=freq,degree=degree,kind=kind,seed=seed,core=core,threads=threads,rhs=rhs,trial=trial)
    batches=[]
    old=sweep.solve
    def capture(factor,b,*a,**kw):
        idx=len(batches)
        before=b.copy()
        x=old(factor,b,*a,**kw)
        if direct:
            if idx%2==0:np.save(path/f'a{idx//2}',factor.a)
            np.save(path/f'b{idx}',before)
            held=np.zeros_like(b)
        else:
            held=before-factor.a.matmul(x)
        batches.append((before,x.copy(),held))
        return x
    t=time.perf_counter()
    with execution_scope(opts,limit_blas=True),compact_samples(),patch.object(sweep,'solve',capture if fold=='audit' else old):
        res=solver(data,[freq],list(range(361)),geometry_units='meters',strict_quality_gate=False,compute_condition_number=True)
    wall=time.perf_counter()-t
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    m=res['metadata']
    fields=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in res['samples']]).reshape(361,2)
    assert np.isfinite(fields).all() and m['dense_largest_system']==4*n*degree
    ops=m.get('compressed_factors',[]) or []
    rec.update(digest=digest(fields),wall=wall,rss=peak,backend=m['linear_backend'],gates=bool(m['quality_gate']['passed']),
              extra=[{k:v for k,v in s.items() if k.startswith("retained_") or k=="sweep_compression"} for s in ops],condition=m['condition_est_max'],weights=events,stages=m['runtime_profile']['stage_seconds'],
              requests=sum(op['compressed'].get('geometry_coefficients',0) for op in ops),
              retained=sum(op['compressed'].get('retained_bytes',0) for op in ops)/2**20,
              ranks=[op['compressed'].get('max_rank',0) for op in ops],
              inverse=max([x['max_rank'] for op in ops for x in op.get('preconditioners',[])]+[0]))
    if fold=='audit':
        if direct:np.save(path/'fields',fields)
        if kind=='circle':
            from series import error
            rec['series']=error(fields,core,freq)
        rec.update(compare(fields,np.load(path/'fields.npy')))
        checks=[]
        assert [x[0].shape[1] for x in batches]==[256,105,256,105]
        for idx,(b,x,h) in enumerate(batches):
            if idx%2==0:
                mat=np.load(path/f'a{idx//2}.npy',mmap_mode='r')
                norm=np.linalg.norm(mat,np.inf)
                scale=equilibrated_scaling_and_norm_1(mat)
            assert np.array_equal(b,np.load(path/f'b{idx}.npy'))
            r=b-mat@x
            checks.append(dict(channel='VV' if idx<2 else 'HH',columns=b.shape[1],total=meas(x,b,r,scale,norm),
                               solve=meas(x,b,h,scale,norm),operator=meas(x,b,r-h,scale,norm)) if not direct
                               else dict(columns=b.shape[1],total=meas(x,b,r,scale,norm)))
        rec['checks']=checks
    print(json.dumps(rec,allow_nan=False))
if __name__=='__main__':run(*sys.argv[1:])
