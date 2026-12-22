"""A single direct multi-frequency request per fresh process."""
import sys, time, hashlib, json, types, warnings, subprocess
from pathlib import Path
cases=('duet','mantle')
def execute(root,key,name):
    sys.path.insert(0,'challenge')
    import run
    from specimens import extra_case
    import numpy as np
    assert root==sys.argv[1] and key in cases
    geo,path,unit,_,degree=extra_case(run.G,key)
    freqs=[1.,2.,3.]
    opt=dict(run.automatic_options(2.),factorization='automatic',mesh_strategy='global',
             basis_order=degree,angle_batch_size=256,assembly_threads=1,blas_threads=1)
    seeds=iter(range(4100500,4101000))
    run.h.secrets=types.SimpleNamespace(randbits=lambda bits:next(seeds))
    meshes=[]
    original=run.solver._build_linear_coupled_infos
    def track(m,*args,**kw):
        h=hashlib.sha256(np.array([n.xy for n in m.nodes],dtype='<f8').tobytes())
        h.update(np.asarray([(e.seg_type,e.ibc_flag,e.pos_mat,e.neg_mat,*e.node_ids) for e in m.elements],dtype='<i8').tobytes())
        meshes.append(h.hexdigest())
        return original(m,*args,**kw)
    run.solver._build_linear_coupled_infos=track
    with warnings.catch_warnings(record=True) as warnings_seen:
        start=time.perf_counter()
        with run.execution_scope(opt,limit_blas=True),run.compact_samples():
            z=run.solver.solve_monostatic_rcs_2d(geo,freqs,list(range(361)),geometry_units=unit,material_base_dir=path,
                        strict_quality_gate=True,compute_condition_number=True)
        seconds=time.perf_counter()-start
    v=z['samples']
    assert z['metadata']['quality_gate']['passed'] and len(v)==2166
    y=np.full((3,361,2),np.nan,dtype='<c16')
    for a in v:
        i=freqs.index(a['frequency_ghz'])
        y[i,int(a['theta_inc_deg']),int(a['polarization']=='HH')]=complex(a['rcs_amp_real'],a['rcs_amp_imag'])
    assert np.isfinite(y).all() and len(set(meshes))==3
    doc=dict(case=key,arm=root,backend=z['metadata']['linear_backend'],seconds=seconds,peak=run.peak(),
             fields=run.sha(y),meshes=meshes,warnings=len(warnings_seen),condition=z['metadata']['condition_est_max'])
    with open(name+'.npy','xb') as f:np.save(f,y,allow_pickle=False)
    with open(name+'.json','x') as f:json.dump(doc,f,allow_nan=False)

def drive(key):
    repeated='repeat' in sys.argv

    d=Path('data', 'repeat' if repeated else 'sweep',key)
    d.mkdir(exist_ok=True,parents=True)
    for rep in range(3):
        order=('stock','rc') if (cases.index(key)+rep+repeated)%2==0 else ('rc','stock')
        for a in order:
            name=str(d/(a+str(rep)))
            if Path(name+'.cost').exists():continue
            start=time.perf_counter()
            subprocess.run([sys.executable,__file__,a,key,name],check=True)
            wall=time.perf_counter()-start
            with open(name+'.cost','x')as f:json.dump(dict(wall=wall),f)
            print(key,a,rep,round(wall,2),flush=True)
if __name__=='__main__':
    if len(sys.argv)>3: execute(*sys.argv[1:])
    else:drive(sys.argv[1])
