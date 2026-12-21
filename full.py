"""Read-only all-row audit of G2D-0052 solutions. No LU or fitted approximation."""
import hashlib, json, time, sys, resource, gc, os
from types import SimpleNamespace
from pathlib import Path
here=Path(__file__).resolve().parent
lab=here.parent/'lab'
sys.path.insert(0,str(lab))
import large
from large import trial,probe,np
from controls import control
from ghost_backend.twod import solver
from ghost_backend.twod.formulations import regions,combined_regions as cr,dielectric,sheet
from ghost_backend.twod.assembly import scatter
from ghost_backend.linalg import dense
from ghost_backend.execution import cpu
class Finished(Exception): pass

def run(key):
    reference=Path(os.environ.get('CAPTURES',lab/'work'))
    reduced=key.startswith('small')
    name=key.removeprefix('small')
    docs=json.loads((lab/'results'/('reduced.json' if reduced else 'large.json')).read_bytes())[name]
    scene,path,units,f,p=(control if reduced else large.shape)(name)
    original=solver._build_linear_coupled_infos
    @cpu.kernel_tables
    def capture(mesh,mats,freq,pol,k0):
        assert cpu.current_state() is not None
        digest=hashlib.sha256(np.array([node.xy for node in mesh.nodes],dtype='<f8').tobytes())
        digest.update(np.asarray([(e.seg_type,e.ibc_flag,e.pos_mat,e.neg_mat,*e.node_ids) for e in mesh.elements],dtype='<i8').tobytes())
        assert digest.hexdigest()==docs['mesh']
        for j,channel in enumerate(('TE','TM')):
            infos=original(mesh,mats,freq,channel,k0)
            start=time.monotonic()
            n=docs['size']
            limit=Path('/sys/fs/cgroup/memory.max')
            if limit.exists() and limit.read_text().strip().isdigit():
                assert int(limit.read_text())-int(limit.with_name('memory.current').read_text())>16*n*n+2*2**30
            blocks=None
            if name in ('skew3750','shield15'):
                matrix,layout=scatter.assemble_multi(mesh,infos,channel,8,8)
                blocks=cr.condition_balance_blocks(layout)
                rhs=lambda t:regions.rhs_many(mesh,layout,k0,t)
            elif name=='magnetic':
                matrix=dielectric.assemble_system(mesh,infos,channel,k0)
                rhs=lambda t:dielectric.rhs_many(mesh,k0,t,readonly=True)
            else:
                assert name=='cards'
                matrix,ends=sheet.assemble_system(mesh,infos,channel,k0)
                rhs=lambda t:sheet.rhs_many(mesh,k0,t,channel,ends)
            assert isinstance(matrix,np.ndarray) and matrix.shape==(n,n)
            elapsed=time.monotonic()-start
            bad,norm,rows=dense.checked_row_norms(matrix)
            assert bad is None
            scaling=dense.equilibrated_scaling_and_norm_1(matrix,row_max=rows)
            assert scaling is not None
            if blocks is not None:
                scaling=cr.balanced_condition_scaling(matrix,scaling,blocks)
            params=SimpleNamespace(matrix_inf=norm,_condition_scaling=scaling)
            results=[]
            for t,theta in enumerate((np.arange(256.),np.arange(256.,361.))):
                b=rhs(theta)
                idx=2*j+t
                ref=docs['batches'][idx]
                assert ref['excitation']==probe.sha(b)
                batch={'columns':len(theta),'rhs':ref['excitation']}
                arms=['base','radial']
                if key=='cards':
                    location=here/'work'/key
                    saved=location/'together.json'
                    if not saved.exists():
                        raise RuntimeError('Run the 15k cards captures before the full audit')
                    meta=json.loads(saved.read_bytes())
                    stock=json.loads((location/'base.json').read_bytes())
                    assert stock['fields']==docs['base'] and stock['batches'][idx]['x']==ref['base']
                    assert meta['scene']==docs['scene'] and meta['mesh']==docs['mesh']
                    assert meta['batches'][idx]['b']==ref['excitation']
                    ref['together']=meta['batches'][idx]['x']
                    arms.append('together')
                for arm in arms:
                    folder=location if arm=='together' else reference/key
                    x=np.load(folder/(arm+'-x%d.npy'%idx),allow_pickle=False)
                    assert probe.sha(x)==ref[arm] and x.shape==b.shape
                    e= b-matrix@x
                    physical,eq=dense.DenseFactor.backward_errors_by_column(params,x,b,e)
                    assert np.isfinite(physical).all() and np.isfinite(eq).all()
                    batch[arm]=[float(physical.max()),float(eq.max()),int(sum(physical>1e-12)),int(sum(eq>1e-12))]
                    if reduced:
                        compare=docs['audits'][idx]['audit'][arm]
                        assert compare[2:]==batch[arm][2:] and np.allclose(compare[:2],batch[arm][:2],atol=3e-15,rtol=0)
                    del x,e
                results.append(batch)
            rec=dict(key=key,n=n,channel=channel,mesh=docs['mesh'],norm=float(norm),balance=blocks is not None,
                     batches=results,assembly=elapsed,total=time.monotonic()-start,peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
            print(key,channel,elapsed,results[0]['radial'],results[1]['radial'],flush=True)
            (here/os.environ.get('AUDIT_OUT','results')/('full-'+key+'-'+channel+'.json')).write_text(json.dumps(rec,allow_nan=False,indent=2)+'\n')
            del matrix,params,scaling,b,rows
            gc.collect()
        raise Finished
    solver._build_linear_coupled_infos=capture
    options=dict(trial.automatic_options(7.5),basis_order=p,mesh_strategy='global',angle_batch_size=256,assembly_threads=1,blas_threads=1)
    try:
        with trial.execution_scope(options,limit_blas=True),trial.compact_samples():
            solver.solve_monostatic_rcs_2d(scene,[f],list(range(361)),geometry_units=units,material_base_dir=path,
                strict_quality_gate=True,compute_condition_number=True)
    except Finished:pass
    else:raise AssertionError('expected audit-only stop')
    finally:solver._build_linear_coupled_infos=original
if __name__=='__main__':run(sys.argv[1])
