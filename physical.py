"""Numerical checks distinct from the timing sample."""
import json,sys
from pathlib import Path
import compare
from compare import study,trial,np,candidates
from extension import make
import circle
from ghost_backend.twod import solver
from ghost_backend.execution.options import execution_scope,automatic_options
def bistatic(key,arm):
    candidates.install(arm)
    if arm=='together':
        import radial
        radial.install()
    make_case=make if key=='fansmall' else trial.specimen
    scene,path,units,f,p=make_case(key)
    inc=list(range(0,360,15))
    obs=list(range(360))
    opts=dict(automatic_options(3.),factorization='dense' if arm=='dense' else 'compressed',
              basis_order=p,mesh_strategy='global',angle_batch_size=256,assembly_threads=1,blas_threads=1,
              rhs_compression='off' if arm=='dense' else 'auto')
    with execution_scope(opts,limit_blas=True):
        r=solver.solve_bistatic_rcs_2d(scene,[f],inc,obs,geometry_units=units,material_base_dir=path,
              strict_quality_gate=True,compute_condition_number=True)
    meta=r['metadata']
    assert meta['quality_gate']['passed']
    grid=np.full((len(inc),360,2),np.nan,dtype=complex)
    for el in r['samples']:
        i=inc.index(el['theta_inc_deg'])
        j=obs.index(el['theta_scat_deg'])
        k=('VV','HH').index(el['polarization'])
        assert np.isnan(grid[i,j,k])
        grid[i,j,k]=complex(el['rcs_amp_real'],el['rcs_amp_imag'])
    assert np.isfinite(grid).all()
    d=study/'work'/('physics-'+key)
    d.mkdir(exist_ok=True)
    np.save(d/(arm+'.npy'),grid,allow_pickle=False)
    ref=np.load(d/'dense.npy',allow_pickle=False)
    vs=trial.compare(grid.reshape(-1,2),ref.reshape(-1,2))
    sub=grid[:,inc,:]
    forward=grid[np.arange(len(inc)),(np.array(inc)+180)%360]
    ratio=np.mean(abs(grid)**2,axis=1)/(4*forward.imag)
    rec=dict(arm=arm,key=key,n=int(meta['dense_largest_system']),backend=meta.get('linear_backend'),events=candidates.events,
             error=vs,reciprocity=(np.max(abs(sub-sub.transpose(1,0,2)),axis=(0,1))/np.max(abs(sub),axis=(0,1))).tolist(),
             power_min=ratio.min(axis=0).tolist(),power_max=ratio.max(axis=0).tolist(),fields=trial.sha(grid))
    print(key,arm,rec['n'],rec['backend'],vs['peak'],rec['events'],flush=True)
    (study/'results'/('physics-'+key+'-'+arm+'.json')).write_text(json.dumps(rec,indent=2,allow_nan=False)+'\n')

def concentric(key,arm):
    trial.specimen=circle.concentric
    compare.trial_case(key,arm,arm)
    x=np.load(study/'work'/key/(arm+'.npy'),allow_pickle=False)
    a,b=circle.series(22),circle.series(27)
    rec=dict(series_change=float(abs(a/b-1).max()),relative_error=np.max(abs(x/b-1),axis=0).tolist())
    print(key,arm,rec,flush=True)
    (study/'results'/('series-'+key+'-'+arm+'.json')).write_text(json.dumps(rec,indent=2)+'\n')

if __name__=='__main__':
    (concentric if sys.argv[1].startswith('cyl') else bistatic)(*sys.argv[1:])
