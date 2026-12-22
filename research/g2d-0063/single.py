"""Run a single polarisation reference per fresh process if the second channel lacks live headroom."""
from pathlib import Path
import sys,json,subprocess,numpy as np,hashlib
sys.path.insert(0,'base')
if len(sys.argv)>1:
    # Reuse the fixture and exact hashing in run.py. The script below has no product edits.
    import run
    from ghost_backend.linalg import sweep
    solver=run.solver
    key='wideinsert_16_2.5'
    scene,path,u,f,p=run.specimen(key)
    d=Path('large')/key
    index=int(sys.argv[2])
    pol=('VV','HH')[index]
    refs=[json.loads((d/(k+'.json')).read_bytes()) for k in ('new','stock')]
    assert refs[0]['scene']==refs[1]['scene']==hashlib.sha256(json.dumps(({k:v for k,v in scene.items() if k!='source_path'},u,f,p),sort_keys=True).encode()).hexdigest()
    saved=[]
    build=solver._build_linear_coupled_infos
    meshes=[]
    def track(m,*a,**kw):
        digest=hashlib.sha256(np.array([n.xy for n in m.nodes],dtype='<f8').tobytes())
        digest.update(np.asarray([(e.seg_type,e.ibc_flag,e.pos_mat,e.neg_mat,*e.node_ids) for e in m.elements],dtype='<i8').tobytes())
        meshes.append(digest.hexdigest())
        return build(m,*a,**kw)
    solver._build_linear_coupled_infos=track
    orig=sweep.solve
    def capture(factor,rhs,*a,**kw):
        x=orig(factor,rhs,*a,**kw)
        i=len(saved)+2*index
        entry=dict(shape=list(x.shape),b=run.sha(rhs),x=run.sha(x),audit={})
        assert factor._condition_scaling is not None
        for r in refs:
            tag=r['tag']
            y=np.load(d/(tag+f'-x{i}.npy'),allow_pickle=False)
            c=r['batches'][i]
            assert c['x']==run.sha(y) and c['b']==entry['b'] and x.shape==y.shape
            pp,eq=factor.backward_errors_by_column(y,rhs,rhs-factor.a@y)
            assert np.isfinite(pp).all() and np.isfinite(eq).all()
            entry['audit'][tag]=[float(pp.max()),float(eq.max()),int((pp>1e-12).sum()),int((eq>1e-12).sum())]
        saved.append(entry)
        return x
    sweep.solve=capture
    opts=dict(run.automatic_options(6.),basis_order=p,mesh_strategy='global',angle_batch_size=256,
              assembly_threads=4,blas_threads=4,factorization='dense',rhs_compression='off',dense_residual_storage='memory')
    with run.execution_scope(opts,limit_blas=True),run.compact_samples():
        z=solver.solve_monostatic_rcs_2d_single_polarization(scene,[f],list(range(361)),('TE','TM')[index],
            geometry_units=u,material_base_dir=path,strict_quality_gate=True,compute_condition_number=True)
    md=z['metadata']
    assert [v['theta_inc_deg'] for v in z['samples']]==list(range(361))
    values=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag'])for v in z['samples']])
    assert np.isfinite(values).all() and len(saved)==2 and meshes and all(set(meshes)=={r['mesh']} for r in refs)
    assert md['quality_gate']['passed']
    np.save(d/(pol+'.npy'),values,allow_pickle=False)
    (d/(pol+'.json')).write_text(json.dumps(dict(quality=True,peak=run.peak(),mesh=meshes[0],batches=saved,fields=run.sha(values))))
    print(pol,run.peak(),flush=True)
else:
    d=Path('large/wideinsert_16_2.5')
    for i,tag in enumerate(('VV','HH')):
        avail=int(Path('/sys/fs/cgroup/memory.max').read_text())-int(Path('/sys/fs/cgroup/memory.current').read_text())
        if avail<7*2**30:raise MemoryError('wait for 7 GiB of headroom')
        if not (d/(tag+'.json')).exists():
            subprocess.run([sys.executable,__file__,'tools/GHOST',str(i)],check=True)
    sys.argv.append('tools/GHOST')
    import run
    x,y=[json.loads((d/(k+'.json')).read_bytes()) for k in ('VV','HH')]
    values=[np.load(d/(k+'.npy'),allow_pickle=False)for k in ('VV','HH')]
    assert x['mesh']==y['mesh'] and [run.sha(a)for a in values]==[x['fields'],y['fields']]
    z=np.column_stack(values)
    obj=dict(tag='ref',scene=json.loads((d/'new.json').read_bytes())['scene'],quality=True,batches=x['batches']+y['batches'],mesh=x['mesh'],fields=run.sha(z),
        comparisons={k:run.compare(np.load(d/(k+'.npy'),allow_pickle=False),z)for k in ['new','stock']})
    np.save(d/'ref.npy',z,allow_pickle=False)
    (d/'ref.json').write_text(json.dumps(obj,allow_nan=False))
    print(obj['comparisons'])
