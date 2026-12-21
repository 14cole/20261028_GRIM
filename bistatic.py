"""Check a 24 by 360 angle grid including the reciprocal directions and forward scattering."""
import json
import numpy as np
import trial,radial
from shapes import geometry,FREQ
from pathlib import Path
from probe import solver,automatic_options,execution_scope
def evaluate(key):
    scene,path,units=geometry(trial.G,key)
    inc=list(range(0,360,15))
    obs=list(range(360))
    options=dict(automatic_options(2.),basis_order=1,mesh_strategy='global',angle_batch_size=256,
                 assembly_threads=1,blas_threads=1,factorization='dense',rhs_compression='off')
    with execution_scope(options,limit_blas=True):
        sol=solver.solve_bistatic_rcs_2d(scene,[FREQ[key]],inc,obs,geometry_units=units,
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
        n=sol['metadata']['dense_largest_system'])
if __name__=='__main__':
    result={}
    for key in ['notch','shield','ramp','magnet','backed','insert','islands','loose']:
        x,old=evaluate(key)
        radial.install()
        try:
            y,new=evaluate(key)
        finally:
            radial.op._integrate_linear_touching_pairs_sk_batched=radial.base
        delta=trial.compare(y.reshape(-1,2),x.reshape(-1,2))
        assert delta['peak']<1e-10
        result[key]=dict(original=old,radial=new,difference=delta)
        print(key,old,delta['peak'],flush=True)
    Path('results/bistatic.json').write_text(json.dumps(result,indent=2)+'\n')
