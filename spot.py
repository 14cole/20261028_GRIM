"""Independent random physical-row check on fresh stock oracle rows. All RHS, not an all-row test."""
from compare import study as here
from extension import make
import large
from large import trial,probe,np,sys,hashlib,json
from ghost_backend.compressed.coefficients import NativeOracle
from ghost_backend.compressed.regional_coefficients import PreparedOracle
from ghost_backend.twod.formulations import sheet,regions
from ghost_backend.twod import solver
class Complete(Exception):pass
def sample(key,rows=320):
    assert key in ('fan','shell')
    name=key
    arms=['base','together' if key=='fan' else 'radial']
    directory=here/'work'/name
    records=[json.loads((directory/(arm+'.json')).read_bytes()) for arm in arms]
    a,b=records
    assert a['mesh']==b['mesh'] and a['scene']==b['scene']
    n=a['n']
    original=solver._build_linear_coupled_infos
    s,path,units,f,p=make(key)
    checks={}
    from ghost_backend.execution import cpu
    @cpu.kernel_tables
    def inspect(mesh,mats,freq,pol,k0):
        digest=hashlib.sha256(np.array([node.xy for node in mesh.nodes],dtype='<f8').tobytes())
        digest.update(np.asarray([(e.seg_type,e.ibc_flag,e.pos_mat,e.neg_mat,*e.node_ids) for e in mesh.elements],dtype='<i8').tobytes())
        assert a['mesh']==digest.hexdigest()
        # Two independent fresh draws, random within strata of the original DOF indices.
        for j,channel in enumerate(('TE','TM')):
            infos=original(mesh,mats,freq,channel,k0)
            if key=='shell':
                assert solver._dense_formulation_resources(mesh,infos,channel,None)['formulation']=='multi_region'
                oracle=PreparedOracle(mesh,infos,channel)
                right=lambda t:regions.rhs_many(mesh,oracle.layout,k0,t)
            else:
                kind='sheet'
                oracle=NativeOracle(mesh,infos,channel,k0,kind)
                right=lambda t:sheet.rhs_many(mesh,k0,t,channel,oracle.endpoints)
            assert oracle.n==n,(key,n,oracle.n)
            rng=np.random.default_rng(546017+j)
            edges=np.linspace(0,n,rows+1,dtype=int)
            ids=rng.integers(edges[:-1],edges[1:])
            co=np.empty((rows,n),complex)
            for begin in range(0,n,768):
                z=slice(begin,min(n,begin+768))
                co[:,z]=oracle.get(ids,np.arange(z.start,z.stop))
            assert np.isfinite(co).all()
            norm=np.max(np.abs(co).sum(axis=1))
            detail=[]
            for angles in (np.arange(256.),np.arange(256.,361.)):
                rhs=right(angles)
                sha=probe.sha(rhs)
                possible=[i for i,v in enumerate(a['batches']) if v['b']==sha and i//2==j]
                assert len(possible)==1,(key,channel,possible,[i for i,v in enumerate(a['batches'])if v['b']==sha])
                batch=possible[0]
                results=[]
                for r,arm in zip(records,arms):
                    meta=r['batches'][batch]
                    x=np.load(directory/(arm+'-x'+str(batch)+'.npy'),allow_pickle=False)
                    assert meta['x']==probe.sha(x) and meta['b']==sha and x.shape==rhs.shape
                    ri=np.max(abs(rhs[ids]-co@x),axis=0)
                    den=norm*np.max(abs(x),axis=0)+np.max(abs(rhs),axis=0)
                    e=ri/den
                    assert np.isfinite(e).all()
                    results.append(dict(method=arm,physical_max=float(e.max()),above=int((e>1e-12).sum())))
                detail.append(dict(columns=len(angles),rhs=sha,measurements=results))
                print(key,channel,batch,results,flush=True)
            checks[channel]=dict(rows=len(ids),ids=probe.sha(ids),matrix=probe.sha(co),norm=float(norm),batches=detail)
        raise Complete
    solver._build_linear_coupled_infos=inspect
    options=dict(trial.automatic_options(5.5),basis_order=p,mesh_strategy='global',angle_batch_size=256,assembly_threads=1,blas_threads=1)
    with trial.execution_scope(options,limit_blas=True),trial.compact_samples():
        try:solver.solve_monostatic_rcs_2d(s,[f],list(range(361)),geometry_units=units,material_base_dir=path,
             strict_quality_gate=True,compute_condition_number=True)
        except Complete:pass
        else:raise AssertionError('expected audit-only stop')
        finally:solver._build_linear_coupled_infos=original
    assert len(checks)==2
    (here/'results'/('rows-'+name+'.json')).write_text(json.dumps(checks,indent=2)+'\n')
if __name__=='__main__':sample(sys.argv[1])
