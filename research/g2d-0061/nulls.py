from pathlib import Path
import run as trial
from ghost_backend.geometry import io
import scenes,sys,json,numpy as np
D=Path(__file__).resolve().parent
def run(k,compiled,mode):
    data=json.loads((D/'points'/(k+'.json')).read_bytes())
    angles=[];obs=list(range(360))
    for p in data:
        angles.extend([p['inc'],p['obs']])
        offsets=np.r_[0.,np.geomspace(1e-14,1e-3,44),.999e-4,1.001e-4,.99e-4,1.01e-4]/p['speed']
        obs.extend(p['obs']+np.r_[offsets,-offsets]);obs.append(p['inc'])
    angles=list(map(float,np.unique(angles)))
    obs=list(map(float,np.unique(obs)))
    n,f,degree=scenes.spec[k]
    scene=scenes.geometry(io,k,n)
    if compiled=='both':
        import radial,panels
        radial.install()
        panels.install()
    from types import SimpleNamespace
    import random
    trial.h.secrets=SimpleNamespace(randbits=random.Random(923641).getrandbits)
    opts=dict(trial.automatic_options(3.),factorization=mode,basis_order=degree,mesh_strategy='global',
        angle_batch_size=256,assembly_threads=1,blas_threads=1,rhs_compression='off')
    with trial.execution_scope(opts,limit_blas=True),trial.compact_samples():
        r=trial.solver.solve_bistatic_rcs_2d(scene,[f],angles,obs,geometry_units='meters',
               material_base_dir=str(trial.G),strict_quality_gate=True,compute_condition_number=True)
    meta=r['metadata']
    assert meta['quality_gate']['passed']
    v=np.array([complex(y['rcs_amp_real'],y['rcs_amp_imag']) for y in r['samples']]).reshape(len(angles),len(obs),2)
    assert np.isfinite(v).all()
    out=Path(sys.argv[5])/k;out.mkdir(exist_ok=True)
    file=out/(compiled+mode+'.npy')
    with file.open('xb') as h:np.save(h,v,allow_pickle=False)
    ref=np.load(out/'stockdense.npy',allow_pickle=False)
    peak=abs(ref).max(axis=1,keepdims=True)
    a=abs(ref)/peak
    rel=abs(v-ref)/peak
    ok=a>=1e-4
    ratio=v[ok]/ref[ok]
    assert (a<1.e-5).any()
    doc=dict(case=k,mode=mode,method=compiled,backend=meta['linear_backend'],n=meta['dense_largest_system'],proxy=bool(getattr(trial.h,'LAST',None)),
        count=v.size,minimum=float(a.min()),peak=float(rel.max()),max_dark=float(rel[~ok].max()),
        dark=int((~ok).sum()),db=float(abs(20*np.log10(abs(ratio))).max()),
        phase=float(abs(np.angle(ratio,deg=True)).max()),
        digest=trial.sha(v),reference=trial.sha(ref))
    (Path(sys.argv[5])/('null-'+k+'-'+compiled+'-'+mode+'.json')).write_text(json.dumps(doc,indent=2,allow_nan=False)+'\n')
    print(k,compiled,mode,doc['dark'],doc['max_dark'],doc['phase'],flush=True)
if __name__=='__main__':run(*sys.argv[2:5])
