"""Single-frequency ablation of the 10 GHz exception. No changes to production tolerances."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
def trial(out,mode,rhs):
    from material import setup,solver,automatic_options,execution_scope,compact_samples
    from ghost_backend.twod.preparation import sweep_mesh_scope
    s,d,u=setup('coat')
    opts=dict(automatic_options(5.),assembly_threads=1,blas_threads=1,basis_order=1,
              mesh_strategy='global',factorization=mode,rhs_compression=rhs,angle_batch_size=256)
    with execution_scope(opts,limit_blas=True),compact_samples(),sweep_mesh_scope(list(range(1,11))):
        data=solver(s,[10.],list(range(361)),geometry_units=u,material_base_dir=d,
                    strict_quality_gate=True,compute_condition_number=True)
    z=np.array([complex(t['rcs_amp_real'],t['rcs_amp_imag']) for t in data['samples']]).reshape(361,2)
    meta=data['metadata']
    assert meta['dense_largest_system']==2102 and meta['quality_gate']['passed']
    np.savez(out,z=z,backend=meta['linear_backend'],condition=meta['condition_est_max'])
def main():
    from validate import compare
    result=[]
    timed=np.load('raw/coat-main1.npy')[-1]
    with tempfile.TemporaryDirectory() as tmp:
        dst=Path(tmp)/'result.npz'
        prior={}
        for tree in ['BASE','B']:
            g=os.environ[tree]
            for mode in ['dense','compressed']:
                for rhs in ['off','auto']:
                    env=dict(os.environ,G=g,PYTHONPATH=g+os.pathsep+str(Path(__file__).resolve().parent))
                    subprocess.run([sys.executable,'-B',__file__,str(dst),mode,rhs],env=env,check=True)
                    with np.load(dst) as obj:
                        z=obj['z']
                        backend=str(obj['backend'])
                        condition=float(obj['condition'])
                    if not result:ref=z
                    prior[tree,mode,rhs]=z
                    assert np.isfinite(z).all()
                    if tree=='B':assert z.tobytes()==prior['BASE',mode,rhs].tobytes()
                    over=np.argwhere(abs(z-ref)/np.max(abs(ref),axis=0)>1e-10)
                    entry=dict(tree=tree,mode=mode,rhs=rhs,backend=backend,condition=condition,
                               sha=hashlib.sha256(z.tobytes()).hexdigest(),timed_main=z.tobytes()==timed.tobytes(),
                               vs_dense=compare(z,ref),vs_direct_rhs=compare(z,prior[tree,mode,'off']),
                               exceedances=[[int(i),['VV','HH'][j]] for i,j in over])
                    print(tree,mode,rhs,entry['timed_main'],entry['vs_dense']['field'],entry['vs_direct_rhs']['field'],entry['exceedances'],flush=True)
                    result.append(entry)
    Path('tables/coat10.json').write_text(json.dumps(result,allow_nan=False)+'\n')
if __name__=='__main__':
    if len(sys.argv)==1:main()
    else:trial(*sys.argv[1:])
