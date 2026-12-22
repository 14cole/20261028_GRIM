"""Multi-angle reciprocity, balance and same-mesh direct comparisons."""
import sys,json,os,types
from pathlib import Path
import numpy as np
import run
from run import solver,automatic_options,execution_scope
def evaluate(key,arm):
    scene,path,units,f,p=run.specimen(key)
    assert p==1
    seeds=iter(range(4100500,4100600))
    run.h.secrets=types.SimpleNamespace(randbits=lambda bits:next(seeds))
    if hasattr(run.h,'LAST'):delattr(run.h,'LAST')
    inc=list(range(0,360,15))
    obs=list(range(360))
    options=dict(automatic_options(2.),basis_order=1,mesh_strategy='global',angle_batch_size=256,
                 assembly_threads=1,blas_threads=1,factorization='dense' if arm=='ref' else 'compressed',rhs_compression='off')
    with execution_scope(options,limit_blas=True):
        sol=solver.solve_bistatic_rcs_2d(scene,[f],inc,obs,geometry_units=units,
            material_base_dir=path,strict_quality_gate=True,compute_condition_number=True)
    assert sol['metadata']['quality_gate']['passed']
    grid=np.full((len(inc),360,2),np.nan,dtype=complex)
    for z in sol['samples']:
        i=inc.index(z['theta_inc_deg'])
        j=obs.index(z['theta_scat_deg'])
        p=('VV','HH').index(z['polarization'])
        assert np.isnan(grid[i,j,p])
        grid[i,j,p]=complex(z['rcs_amp_real'],z['rcs_amp_imag'])
    assert np.isfinite(grid).all()
    sub=grid[:,inc,:]
    forward=grid[np.arange(len(inc)),(np.array(inc)+180)%360]
    ratio=np.mean(abs(grid)**2,axis=1)/(4*forward.imag)
    return grid,dict(reciprocity=(np.max(abs(sub-sub.transpose(1,0,2)),axis=(0,1))/np.max(abs(sub),axis=(0,1))).tolist(),
        scatter_extinction_min=ratio.min(axis=0).tolist(),scatter_extinction_max=ratio.max(axis=0).tolist(),
        backend=sol['metadata']['linear_backend'],proxy=bool(getattr(run.h,'LAST',None)),n=sol['metadata']['dense_largest_system'])

if __name__=='__main__':
    arm=sys.argv[2]
    if arm=='both':
        import radial,panels
        radial.install()
        panels.install()
    folder=Path(sys.argv[3])
    for key in sys.argv[4:]:
        grid,r=evaluate(key,arm)
        file=folder/(key+'.npy')
        if arm=='ref':
            with file.open('xb') as out:np.save(out,grid,allow_pickle=False)
        else:
            y=np.load(file,allow_pickle=False)
            r['vs_ref']=run.compare(grid.reshape(-1,2),y.reshape(-1,2))
        with (folder/(key+'-'+arm+'.json')).open('x') as o:json.dump(r,o,allow_nan=False)
        print(key,arm,r['n'],r.get('vs_ref',{}).get('peak'),flush=True)
